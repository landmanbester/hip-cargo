"""How generate-cabs gives every cab its image.

Every cab takes its image from the package's image version file, ``cabs/image-version.yml``,
through the include form, so stimela and the container fallback read the same file.
"""

import sys
from collections.abc import Iterator
from functools import reduce
from pathlib import Path

import pytest
import yaml

from hip_cargo.core.generate_cabs import generate_cabs
from hip_cargo.core.generate_function import generate_function
from hip_cargo.utils.config import get_container_image

pytestmark = pytest.mark.unit

CLI_MODULE = """\
from typing import Annotated

import typer

from hip_cargo import stimela_cab


@stimela_cab(name="first", info="The first command.")
def first(x: Annotated[int, typer.Option(help="X.")] = 1):
    pass


@stimela_cab(name="second", info="The second command.")
def second(y: Annotated[str, typer.Option(help="Y.")] = "a"):
    pass
"""


@pytest.fixture
def package_dir(tmp_path: Path) -> Path:
    """A package, ``demo_pkg``, in a src layout, with one CLI module holding two commands."""
    package = tmp_path / "src" / "demo_pkg"
    (package / "cli").mkdir(parents=True)
    (package / "cli" / "commands.py").write_text(CLI_MODULE)
    return package


@pytest.fixture
def installed_package(package_dir: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """``demo_pkg``, importable for the test, as an editable install makes it."""
    (package_dir / "__init__.py").touch()
    monkeypatch.syspath_prepend(str(package_dir.parent))
    yield package_dir
    for name in [name for name in sys.modules if name.split(".")[0] == "demo_pkg"]:
        del sys.modules[name]


def test_every_cab_takes_its_image_from_the_image_version_file(package_dir: Path, tmp_path: Path) -> None:
    generate_cabs([package_dir / "cli" / "commands.py"], output_dir=tmp_path / "cabs")

    for command in ("first", "second"):
        cab_data = yaml.safe_load((tmp_path / "cabs" / f"{command}.yml").read_text())
        assert cab_data["_include"] == ["(.)image-version.yml"]
        assert cab_data["cabs"][command]["image"] == {"_use": "vars.demo_pkg.image"}


def test_the_container_fallback_reads_the_image_the_cab_points_to(installed_package: Path) -> None:
    """stimela follows the cab's include and key, so the fallback must find the same image there."""
    cabs_dir = installed_package / "cabs"
    generate_cabs([installed_package / "cli" / "commands.py"], output_dir=cabs_dir)
    cab_data = yaml.safe_load((cabs_dir / "first.yml").read_text())
    (include,) = cab_data["_include"]
    key_path = cab_data["cabs"]["first"]["image"]["_use"].split(".")
    image = {"registry": "ghcr.io/someone", "name": "demo-pkg", "version": "0.1.0-0123456789ab"}

    # Nest the image under the cab's key, and write the file where the cab's include points.
    image_version_data = reduce(lambda inner, key: {key: inner}, reversed(key_path), image)
    (cabs_dir / include.removeprefix("(.)")).write_text(yaml.safe_dump(image_version_data))

    assert get_container_image("demo-pkg") == "ghcr.io/someone/demo-pkg:0.1.0-0123456789ab"


def test_a_package_with_the_legacy_image_module_is_refused_with_the_migration_steps(
    package_dir: Path, tmp_path: Path
) -> None:
    """The legacy module would leave the package's cabs and its fallback on different images."""
    legacy_module = package_dir / "_container_image.py"
    # The check looks for the file and never imports it.
    legacy_module.write_text('raise AssertionError("generate-cabs imported _container_image.py")\n')

    with pytest.raises(RuntimeError) as refusal:
        generate_cabs([package_dir / "cli" / "commands.py"], output_dir=tmp_path / "cabs")

    message = str(refusal.value)
    assert str(legacy_module) in message
    for step in (
        "hip-cargo-plugins",
        "_fallback_container.py",
        f"Delete {legacy_module}",
        "3.11",
        "tbump.toml",
        "update-cabs",
        "publish-container",
        "Regenerate the cabs",
    ):
        assert step in message, step
    assert not (tmp_path / "cabs").exists()


def test_a_cab_in_the_include_form_keeps_the_container_fallback(package_dir: Path, tmp_path: Path) -> None:
    """generate-function treats any image as having one: the wrapper resolves it at run time."""
    generate_cabs([package_dir / "cli" / "commands.py"], output_dir=tmp_path / "cabs")
    regenerated = tmp_path / "first.py"

    generate_function(tmp_path / "cabs" / "first.yml", output_file=regenerated)

    source = regenerated.read_text()
    assert "backend: Annotated[" in source
    assert "always_pull_images: Annotated[" in source
    assert 'get_container_image("demo-pkg")' in source
