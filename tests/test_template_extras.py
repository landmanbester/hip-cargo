"""The scaffolded tests/test_extras.py catches every extra line that installs on 3.10."""

import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

from hip_cargo.core.init import TEMPLATES_DIR

pytestmark = pytest.mark.unit

pytest.importorskip("tomllib")


@pytest.fixture
def template(tmp_path: Path) -> ModuleType:
    """Load the template test module, pointed at a pyproject in ``tmp_path``."""
    spec = importlib.util.spec_from_file_location("scaffold_test_extras", TEMPLATES_DIR / "test_extras.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.REPO_ROOT = tmp_path
    return module


def _leaking_platforms(module: ModuleType, tmp_path: Path, requirement: str) -> set[str]:
    """Return the ``sys_platform`` values on which ``requirement`` fails the check."""
    (tmp_path / "pyproject.toml").write_text(
        f'[project]\nname = "demo"\n\n[project.optional-dependencies]\nfull = ["{requirement}"]\n'
    )
    leaking = set()
    for platform in module.PLATFORMS:
        try:
            module.test_no_extra_installs_anything_on_python_310(*platform)
        except AssertionError:
            leaking.add(platform[1])
    return leaking


@pytest.mark.parametrize(
    ("requirement", "expected"),
    [
        ("numpy>=2", {"linux", "darwin", "win32"}),
        ("numpy>=2; python_version >= '3.11'", set()),
        ("tbb; platform_machine == 'x86_64'", {"linux"}),
        ("tbb; platform_machine == 'x86_64' and python_version >= '3.11'", set()),
        ("colorama; os_name == 'nt'", {"win32"}),
        ("colorama; os_name == 'nt' and python_version >= '3.11'", set()),
    ],
)
def test_template_flags_requirements_that_install_on_310(
    template: ModuleType, tmp_path: Path, requirement: str, expected: set[str]
) -> None:
    assert _leaking_platforms(template, tmp_path, requirement) == expected
