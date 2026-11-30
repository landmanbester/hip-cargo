"""The wrapper's pre-flight checks the extras a run needs from package metadata (#132).

Each test installs fake distributions (bare ``.dist-info`` directories) on a
temporary ``sys.path`` entry, so nothing real is installed or imported.
"""

import sys
from pathlib import Path
from typing import Annotated, Any
from unittest.mock import MagicMock, patch

import pytest
import typer
import yaml
from upath import UPath

from hip_cargo import ListInt, StimelaMeta, parse_list_int, parse_upath
from hip_cargo.core.generate_function import generate_function
from hip_cargo.utils.extras import missing_requirements, require_extras
from hip_cargo.utils.runner import preflight

FULL = 'extra == "full"'


@pytest.fixture
def site(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    site = tmp_path / "site"
    site.mkdir()
    monkeypatch.syspath_prepend(str(site))
    return site


def install(site: Path, name: str, version: str = "1.0", requires: list[str] = (), extras: list[str] = ()) -> None:
    """Write the metadata of an installed distribution."""
    dist_info = site / f"{name.replace('-', '_')}-{version}.dist-info"
    dist_info.mkdir()
    lines = ["Metadata-Version: 2.1", f"Name: {name}", f"Version: {version}"]
    lines += [f"Provides-Extra: {extra}" for extra in extras]
    lines += [f"Requires-Dist: {req}" for req in requires]
    (dist_info / "METADATA").write_text("\n".join(lines) + "\n")


def as_wrapper(func: Any, package: str = "hcx_demo") -> Any:
    """Make ``func`` look like a generated wrapper in ``<package>.cli``."""
    func.__module__ = f"{package}.cli.run"
    return func


def test_a_fully_installed_extra_passes(site: Path) -> None:
    install(site, "hcx-present", "1.2")
    install(
        site,
        "hcx-demo",
        requires=[
            f"hcx-present>=1.0; {FULL}",
            # Another platform's dependency, and a base dependency: neither is the extra's to check.
            f'hcx-elsewhere; platform_machine == "no-such-machine" and {FULL}',
            "hcx-base-only",
        ],
        extras=["full"],
    )
    assert missing_requirements("hcx-demo", "full") == []
    require_extras("hcx-demo", ["full"])


def test_a_missing_requirement_raises_import_error_naming_it(site: Path) -> None:
    install(site, "hcx-demo", requires=[f"hcx-absent>=2; {FULL}"], extras=["full"])
    with pytest.raises(ImportError, match=r"hcx-demo\[full\] is not fully installed \(missing hcx-absent>=2\)") as err:
        require_extras("hcx-demo", ["full"])
    # A missing dependency, not a bug in the package: the wrapper falls back on it.
    assert err.value.name == "hcx-absent"
    assert "pip install 'hcx-demo[full]'" in str(err.value)


def test_a_version_the_specifier_excludes_counts_as_missing(site: Path) -> None:
    install(site, "hcx-old", "0.5")
    install(site, "hcx-demo", requires=[f"hcx-old>=1.0; {FULL}"], extras=["full"])
    assert missing_requirements("hcx-demo", "full") == ["hcx-old>=1.0 (found 0.5)"]


def test_extras_named_by_a_requirement_are_followed(site: Path) -> None:
    """``full`` may pull in another extra of the package itself, or of another package."""
    install(site, "hcx-other", requires=['hcx-deep; extra == "x"'], extras=["x"])
    install(
        site,
        "hcx-demo",
        requires=[f"hcx-demo[casacore]; {FULL}", f"hcx-other[x]; {FULL}", 'hcx-casa; extra == "casacore"'],
        extras=["full", "casacore"],
    )
    assert missing_requirements("hcx-demo", "full") == ["hcx-casa", "hcx-deep"]


def test_a_package_without_a_full_extra_has_nothing_to_check(site: Path) -> None:
    install(site, "hcx-demo", requires=["hcx-base-only"])
    require_extras("hcx-demo", ["full"])


def test_an_uninstalled_package_is_left_to_the_import(site: Path) -> None:
    require_extras("hcx-not-installed", ["full", "casacore"])


def test_an_undefined_declared_extra_is_an_error(site: Path) -> None:
    install(site, "hcx-demo", extras=["full"])
    with pytest.raises(ValueError, match="does not define the extra 'casacor'"):
        require_extras("hcx-demo", ["full", "casacor"])


@pytest.fixture
def casacore_missing(site: Path) -> None:
    """``full`` is installed, ``casacore`` is not."""
    install(site, "hcx-demo", requires=['hcx-casa; extra == "casacore"'], extras=["full", "casacore"])


def _imager(
    phase_dir: Annotated[str | None, StimelaMeta(metadata={"requires_extra": "casacore"})] = None,
    # Spelled the way pathlib normalises away, as generated wrappers may declare it.
    model: Annotated[
        UPath, typer.Option(parser=parse_upath), StimelaMeta(metadata={"requires_extra": "casacore"})
    ] = "./model.zarr/",
    # No parser: Typer converts the default by the parameter's type.
    beam: Annotated[Path, StimelaMeta(metadata={"requires_extra": "casacore"})] = "beam.fits/",
    # The parser, not the type, turns this default into the value: list("1, 2") is not [1, 2].
    bands: Annotated[
        ListInt, typer.Option(parser=parse_list_int), StimelaMeta(metadata={"requires_extra": "casacore"})
    ] = "1, 2",
    niter: int = 10,
) -> None:
    pass


DEFAULTS = {
    "phase_dir": None,
    "model": parse_upath("./model.zarr/"),
    "beam": Path("beam.fits/"),
    "bands": [1, 2],
    "niter": 10,
}


@pytest.mark.usefixtures("casacore_missing")
def test_a_parameter_at_its_default_needs_no_extra() -> None:
    # Typer parses a path parameter's string default, so it arrives normalised.
    assert DEFAULTS["model"] == UPath("model.zarr")
    preflight(as_wrapper(_imager), {**DEFAULTS, "niter": 3})


@pytest.mark.usefixtures("casacore_missing")
@pytest.mark.parametrize(
    "params",
    [{"phase_dir": "12h00m,-30d"}, {"model": UPath("other.zarr")}, {"beam": Path("other.fits")}, {"bands": [1, 3]}],
)
def test_a_parameter_set_away_from_its_default_needs_its_extra(params: dict[str, Any]) -> None:
    with pytest.raises(ImportError, match=r"hcx-demo\[casacore\]"):
        preflight(as_wrapper(_imager), {**DEFAULTS, **params})


def _cab_with_requires_extra(tmp_path: Path) -> Path:
    cab = {
        "cabs": {
            "process-data": {
                "info": "Process input data",
                "flavour": "python",
                "command": "hcx_demo.core.process_data.process_data",
                "image": "ghcr.io/user/hcx-demo:latest",
                "inputs": {
                    "phase-dir": {
                        "dtype": "str",
                        "info": "Rephase to this direction",
                        "metadata": {"requires_extra": "casacore"},
                    },
                },
                "outputs": {},
            }
        }
    }
    cab_file = tmp_path / "process_data.yml"
    cab_file.write_text(yaml.safe_dump(cab, sort_keys=False))
    return cab_file


@pytest.mark.integration
@pytest.mark.usefixtures("casacore_missing")
class TestGeneratedWrapper:
    """The declaration survives the cab round trip and steers ``--backend``."""

    @pytest.fixture
    def wrapper(self, tmp_path: Path) -> Any:
        output_file = tmp_path / "process_data.py"
        generate_function(_cab_with_requires_extra(tmp_path), output_file=output_file)
        assert 'StimelaMeta(\n            metadata={\n                "requires_extra": "casacore",' in (
            output_file.read_text()
        )
        namespace: dict[str, Any] = {"__name__": "hcx_demo.cli.process_data"}
        exec(compile(output_file.read_text(), str(output_file), "exec"), namespace)
        return namespace["process_data"]

    @pytest.fixture
    def core(self) -> Any:
        core = MagicMock()
        module = MagicMock(process_data=core)
        with patch.dict(
            sys.modules, {"hcx_demo": MagicMock(), "hcx_demo.core": MagicMock(), "hcx_demo.core.process_data": module}
        ):
            yield core

    def test_auto_runs_natively_without_the_option(self, wrapper: Any, core: MagicMock) -> None:
        wrapper(phase_dir=None, backend="auto", always_pull_images=False)
        core.assert_called_once_with(phase_dir=None)

    def test_auto_falls_back_when_the_option_needs_a_missing_extra(
        self, wrapper: Any, core: MagicMock, capsys: pytest.CaptureFixture[str]
    ) -> None:
        mock_run = MagicMock()
        with (
            patch("hip_cargo.utils.config.get_container_image", MagicMock(return_value="img:latest")),
            patch("hip_cargo.utils.runner.run_in_container", mock_run),
        ):
            wrapper(phase_dir="12h00m,-30d", backend="auto", always_pull_images=False)
        core.assert_not_called()
        mock_run.assert_called_once()
        assert "hcx-demo[casacore] is not fully installed" in capsys.readouterr().err

    def test_native_names_the_missing_extra(self, wrapper: Any, core: MagicMock) -> None:
        with pytest.raises(ImportError, match=r"pip install 'hcx-demo\[casacore\]'"):
            wrapper(phase_dir="12h00m,-30d", backend="native", always_pull_images=False)
        core.assert_not_called()
