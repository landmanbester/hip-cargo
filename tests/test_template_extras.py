"""The scaffolded tests/test_extras.py catches every extra line that installs on 3.10."""

import importlib.util
import json
from pathlib import Path
from types import ModuleType

import pytest

from hip_cargo.core.init import TEMPLATES_DIR

pytestmark = pytest.mark.unit

pytest.importorskip("tomllib")

EVERYWHERE = {"linux-x86_64", "linux-aarch64", "darwin-arm64", "win32-AMD64"}


@pytest.fixture
def template(tmp_path: Path) -> ModuleType:
    """Load the template test module, pointed at a pyproject in ``tmp_path``."""
    spec = importlib.util.spec_from_file_location("scaffold_test_extras", TEMPLATES_DIR / "test_extras.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.REPO_ROOT = tmp_path
    return module


def _leaking_platforms(module: ModuleType, tmp_path: Path, extras: dict[str, list[str]]) -> set[str]:
    """Return the ``<sys_platform>-<machine>`` targets on which ``extras`` fail the check."""
    lines = "\n".join(f"{name} = {json.dumps(reqs)}" for name, reqs in extras.items())  # JSON arrays are TOML
    (tmp_path / "pyproject.toml").write_text(
        f'[project]\nname = "demo_pkg"\n\n[project.optional-dependencies]\n{lines}\n'
    )
    leaking = set()
    for os_name, sys_platform, platform_system, machine in module.PLATFORMS:
        try:
            module.test_no_extra_installs_anything_on_python_310(os_name, sys_platform, platform_system, machine)
        except AssertionError:
            leaking.add(f"{sys_platform}-{machine}")
    return leaking


@pytest.mark.parametrize(
    ("requirement", "expected"),
    [
        ("numpy>=2", EVERYWHERE),
        ("numpy>=2; python_version >= '3.11'", set()),
        ("tbb; platform_machine == 'x86_64'", {"linux-x86_64"}),
        ("tbb; platform_machine == 'x86_64' and python_version >= '3.11'", set()),
        ("colorama; os_name == 'nt'", {"win32-AMD64"}),
        ("colorama; os_name == 'nt' and python_version >= '3.11'", set()),
    ],
)
def test_template_flags_requirements_that_install_on_310(
    template: ModuleType, tmp_path: Path, requirement: str, expected: set[str]
) -> None:
    assert _leaking_platforms(template, tmp_path, {"full": [requirement]}) == expected


@pytest.mark.parametrize("self_reference", ["demo-pkg[full]", "Demo_Pkg[full,casacore]"])
def test_template_skips_references_to_the_package_own_extras(
    template: ModuleType, tmp_path: Path, self_reference: str
) -> None:
    # The aggregate installs only what the extras it names install, and those are checked.
    extras = {
        "full": ["numpy>=2; python_version >= '3.11'"],
        "casacore": ["python-casacore; python_version >= '3.11'"],
        "all": [self_reference],
    }
    assert _leaking_platforms(template, tmp_path, extras) == set()
    extras["casacore"] = ["python-casacore"]
    assert _leaking_platforms(template, tmp_path, extras) == EVERYWHERE
