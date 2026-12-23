"""The wrapper's pre-flight checks the extras a run needs from package metadata (#132).

Each test installs fake distributions (bare ``.dist-info`` directories) on a
temporary ``sys.path`` entry, so nothing real is installed or imported.
"""

import sys
from importlib import metadata
from pathlib import Path
from typing import Annotated, Any
from unittest.mock import MagicMock, patch

import pytest
import typer
import yaml
from upath import UPath

from hip_cargo import ListInt, StimelaMeta, parse_list_int, parse_upath
from hip_cargo.core.generate_function import generate_function
from hip_cargo.utils.extras import ExtraStatus, check_extra, require_extras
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


NEVER = 'python_version < "3"'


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
    assert check_extra("hcx-demo", "full") == ExtraStatus(installed_any=True)
    require_extras("hcx-demo", ["full"])


def test_alternative_distribution_provides_the_requested_module(site: Path) -> None:
    install(site, "hcx-demo", requires=[f"HCX.runtime>=1.20; {FULL}"], extras=["full"])
    install(site, "hcx-runtime-gpu", "1.32")
    (site / "hcx_runtime_gpu-1.32.dist-info" / "top_level.txt").write_text("hcx_runtime\n")
    assert check_extra("hcx-demo", "full") == ExtraStatus(installed_any=True)


def test_alternative_version_warns_and_exact_distribution_takes_priority(site: Path) -> None:
    install(site, "hcx-demo", requires=[f"hcx-runtime>=1.20; {FULL}"], extras=["full"])
    install(site, "hcx-runtime-gpu", "1.19")
    (site / "hcx_runtime_gpu-1.19.dist-info" / "top_level.txt").write_text("hcx_runtime\n")
    with pytest.warns(UserWarning, match=r"hcx-runtime>=1.20 \(found hcx-runtime-gpu 1.19\)"):
        require_extras("hcx-demo", ["full"])

    install(site, "hcx-runtime", "1.20")
    with patch.object(metadata, "packages_distributions") as providers:
        assert check_extra("hcx-demo", "full") == ExtraStatus(installed_any=True)
        providers.assert_not_called()


def test_follow_provider_extras_and_scan_once_for_all_missing_packages(site: Path) -> None:
    install(site, "hcx-demo", requires=[f"hcx-runtime[cuda]; {FULL}", f"hcx-absent; {FULL}"], extras=["full"])
    install(site, "hcx-runtime-gpu", requires=['hcx-driver; extra == "cuda"'], extras=["cuda"])
    with patch.object(metadata, "packages_distributions", return_value={"hcx_runtime": ["hcx-runtime-gpu"]}) as scan:
        status = check_extra("hcx-demo", "full")
    scan.assert_called_once_with()
    assert status.missing == [("hcx-driver", "hcx-driver"), ("hcx-absent", "hcx-absent")]


def test_an_extra_with_nothing_installed_says_so_briefly(site: Path) -> None:
    """The lightweight install's normal path, so one short line."""
    install(site, "hcx-demo", requires=[f"hcx-absent-{i}>=2; {FULL}" for i in range(28)], extras=["full"])
    with pytest.raises(ImportError) as err:
        require_extras("hcx-demo", ["full"])
    assert str(err.value) == "hcx-demo[full] is not installed; install it with: pip install 'hcx-demo[full]'"
    # A missing dependency, not a bug in the package: the wrapper falls back on it.
    assert err.value.name == "hcx-absent-0"


def test_a_partly_installed_extra_names_a_few_missing_requirements(site: Path) -> None:
    install(site, "hcx-present")
    install(
        site,
        "hcx-demo",
        requires=[f"hcx-present; {FULL}", *(f"hcx-absent-{i}>=2; {FULL}" for i in range(5))],
        extras=["full"],
    )
    message = (
        r"hcx-demo\[full\] is not fully installed \(missing hcx-absent-0>=2, hcx-absent-1>=2, hcx-absent-2>=2 "
        r"and 2 more\); install it with: pip install 'hcx-demo\[full\]'"
    )
    with pytest.raises(ImportError, match=message) as err:
        require_extras("hcx-demo", ["full"])
    assert err.value.name == "hcx-absent-0"


def test_a_version_the_specifier_excludes_only_warns(site: Path) -> None:
    install(site, "hcx-old", "0.5")
    install(site, "hcx-demo", requires=[f"hcx-old>=1.0; {FULL}"], extras=["full"])
    with pytest.warns(UserWarning, match=r"versions its requirements exclude: hcx-old>=1.0 \(found 0.5\)"):
        require_extras("hcx-demo", ["full"])


def test_an_extra_with_no_requirement_for_this_environment_is_unsupported(site: Path) -> None:
    """#142 marks every line 3.11+, so on 3.10 none applies: that is no install, not a complete one."""
    install(site, "hcx-demo", requires=[f"hcx-numpy; {NEVER} and {FULL}"], extras=["full"])
    assert not check_extra("hcx-demo", "full").supported
    with pytest.raises(ImportError, match=r"hcx-demo\[full\] does not support this environment \(Python ") as err:
        require_extras("hcx-demo", ["full"])
    # No name: the package's own distribution name may equal its import name, which the wrapper re-raises.
    assert err.value.name is None


def test_a_followed_extra_with_no_requirement_here_is_fine(site: Path) -> None:
    """Only the extra being checked must apply; one it names may be for another platform."""
    install(site, "hcx-present")
    install(
        site,
        "hcx-demo",
        requires=[f"hcx-present; {FULL}", f"hcx-demo[gpu]; {FULL}", f'hcx-cupy; {NEVER} and extra == "gpu"'],
        extras=["full", "gpu"],
    )
    require_extras("hcx-demo", ["full"])


def test_extras_named_by_a_requirement_are_followed(site: Path) -> None:
    """``full`` may pull in another extra of the package itself, or of another package."""
    install(site, "hcx-other", requires=['hcx-deep; extra == "x"'], extras=["x"])
    install(
        site,
        "hcx-demo",
        requires=[f"hcx-demo[casacore]; {FULL}", f"hcx-other[x]; {FULL}", 'hcx-casa; extra == "casacore"'],
        extras=["full", "casacore"],
    )
    assert [name for name, _ in check_extra("hcx-demo", "full").missing] == ["hcx-casa", "hcx-deep"]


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
        assert "hcx-demo[casacore] is not installed" in capsys.readouterr().err

    def test_native_names_the_missing_extra(self, wrapper: Any, core: MagicMock) -> None:
        with pytest.raises(ImportError, match=r"pip install 'hcx-demo\[casacore\]'"):
            wrapper(phase_dir="12h00m,-30d", backend="native", always_pull_images=False)
        core.assert_not_called()

    def test_an_unsupported_environment_falls_back_under_auto_and_stops_under_native(
        self, site: Path, wrapper: Any, core: MagicMock, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """Python 3.10 with a #142-style ``full``: no line applies, so the container is the route."""
        metadata_file = site / "hcx_demo-1.0.dist-info" / "METADATA"
        metadata_file.write_text(metadata_file.read_text() + f"Requires-Dist: hcx-numpy; {NEVER} and {FULL}\n")
        mock_run = MagicMock()
        with (
            patch("hip_cargo.utils.config.get_container_image", MagicMock(return_value="img:latest")),
            patch("hip_cargo.utils.runner.run_in_container", mock_run),
        ):
            wrapper(phase_dir=None, backend="auto", always_pull_images=False)
        mock_run.assert_called_once()
        assert "hcx-demo[full] does not support this environment" in capsys.readouterr().err

        with pytest.raises(ImportError, match="does not support this environment"):
            wrapper(phase_dir=None, backend="native", always_pull_images=False)
        core.assert_not_called()
