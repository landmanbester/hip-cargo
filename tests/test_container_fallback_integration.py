"""Integration tests for the container fallback code generation and execution path.

Tests the full flow: cab YAML with image → generate function → verify generated code
compiles and the fallback pattern works correctly when dependencies are missing.
"""

import sys
import tempfile
import warnings
from collections.abc import Callable
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
import yaml

from hip_cargo.core.generate_function import generate_function


class _RaisingFinder:
    """Meta-path finder that makes every ``my_pkg`` import raise ``error``."""

    def __init__(self, error: ImportError) -> None:
        self.error = error

    def find_spec(self, fullname: str, path: Any = None, target: Any = None) -> None:
        if fullname.split(".")[0] == "my_pkg":
            raise self.error
        return None


def _without_full_install() -> Any:
    """Fail ``my_pkg`` imports the way a lightweight install does: naming the dependency."""
    missing = ModuleNotFoundError("No module named 'numpy'", name="numpy")
    return patch.object(sys, "meta_path", [_RaisingFinder(missing), *sys.meta_path])


def _write_cab_with_image(cab_dir: Path) -> Path:
    """Write a minimal cab YAML with an image field for testing."""
    cab = {
        "cabs": {
            "process-data": {
                "info": "Process input data",
                "flavour": "python",
                "command": "my_pkg.core.process_data.process_data",
                "image": "ghcr.io/user/my-pkg:latest",
                "inputs": {
                    "input-ms": {
                        "dtype": "MS",
                        "required": True,
                        "info": "Input measurement set",
                        "policies": {"positional": True},
                    },
                    "threshold": {
                        "dtype": "float",
                        "default": 0.5,
                        "info": "Threshold value",
                    },
                },
                "outputs": {
                    "output-dir": {
                        "dtype": "Directory",
                        "info": "Output directory",
                    },
                },
            }
        }
    }
    cab_file = cab_dir / "process_data.yml"
    with open(cab_file, "w") as f:
        yaml.safe_dump(cab, f, sort_keys=False)
    return cab_file


def _write_cab_without_image(cab_dir: Path) -> Path:
    """Write a minimal cab YAML without an image field."""
    cab = {
        "cabs": {
            "simple-task": {
                "info": "Simple task",
                "flavour": "python",
                "command": "my_pkg.core.simple_task.simple_task",
                "inputs": {
                    "name": {
                        "dtype": "str",
                        "required": True,
                        "info": "Name",
                        "policies": {"positional": True},
                    },
                },
                "outputs": {},
            }
        }
    }
    cab_file = cab_dir / "simple_task.yml"
    with open(cab_file, "w") as f:
        yaml.safe_dump(cab, f, sort_keys=False)
    return cab_file


class TestGeneratedFallbackCodeStructure:
    """Verify the generated Python code has correct container fallback structure."""

    @pytest.mark.integration
    def test_generated_code_with_image_compiles(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)
            cab_file = _write_cab_with_image(tmpdir)
            output_file = tmpdir / "process_data.py"
            generate_function(cab_file, output_file=output_file)

            code = output_file.read_text()
            compile(code, str(output_file), "exec")

    @pytest.mark.integration
    def test_generated_code_contains_fallback_pattern(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)
            cab_file = _write_cab_with_image(tmpdir)
            output_file = tmpdir / "process_data.py"
            generate_function(cab_file, output_file=output_file)

            code = output_file.read_text()

            # Verify the try/except ImportError pattern
            # ruff may normalize quotes to double quotes
            assert 'if backend == "native" or backend == "auto":' in code
            assert "try:" in code
            assert "except ImportError as exc:" in code
            assert 'if backend == "native" or (exc.name or "").split(".")[0] == "my_pkg":' in code

            # Verify container fallback imports
            assert "from hip_cargo.utils.config import get_container_image" in code
            assert "from hip_cargo.utils.runner import run_in_container" in code

            # Verify backend and always_pull_images parameters exist
            assert "backend" in code
            assert "always_pull_images" in code

    @pytest.mark.integration
    def test_generated_code_without_image_has_no_fallback(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)
            cab_file = _write_cab_without_image(tmpdir)
            output_file = tmpdir / "simple_task.py"
            generate_function(cab_file, output_file=output_file)

            code = output_file.read_text()
            compile(code, str(output_file), "exec")

            assert "ImportError" not in code
            assert "run_in_container" not in code
            assert "get_container_image" not in code

    @pytest.mark.integration
    def test_generated_code_has_backend_param_only_with_image(self):
        """backend and always_pull_images should only appear when cab has image."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)

            # With image
            cab_file = _write_cab_with_image(tmpdir)
            output_with = tmpdir / "with_image.py"
            generate_function(cab_file, output_file=output_with)
            code_with = output_with.read_text()
            assert "backend:" in code_with or "backend =" in code_with or "backend='" in code_with

            # Without image
            cab_file = _write_cab_without_image(tmpdir)
            output_without = tmpdir / "without_image.py"
            generate_function(cab_file, output_file=output_without)
            code_without = output_without.read_text()
            assert "always_pull_images" not in code_without


class TestFallbackExecutionPath:
    """Test the actual execution behavior of the generated fallback code."""

    @pytest.mark.integration
    def test_native_import_success_calls_core(self):
        """When core module is importable, it should be called directly."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)
            cab_file = _write_cab_with_image(tmpdir)
            output_file = tmpdir / "process_data.py"
            generate_function(cab_file, output_file=output_file)

            code = output_file.read_text()

            # Create a mock core module
            mock_core = MagicMock()
            mock_module = MagicMock()
            mock_module.process_data = mock_core

            # Execute the generated code with mocked imports
            namespace = {}
            exec(compile(code, str(output_file), "exec"), namespace)
            func = namespace["process_data"]

            with patch.dict(
                "sys.modules",
                {
                    "my_pkg": MagicMock(),
                    "my_pkg.core": MagicMock(),
                    "my_pkg.core.process_data": mock_module,
                },
            ):
                func(
                    input_ms=Path("/data/input.ms"),
                    threshold=0.5,
                    output_dir=Path("/output"),
                    backend="auto",
                    always_pull_images=False,
                )

            mock_core.assert_called_once()

    @pytest.mark.integration
    def test_import_error_triggers_container_fallback(self):
        """When core import fails, should fall back to container execution."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)
            cab_file = _write_cab_with_image(tmpdir)
            output_file = tmpdir / "process_data.py"
            generate_function(cab_file, output_file=output_file)

            code = output_file.read_text()

            namespace = {}
            exec(compile(code, str(output_file), "exec"), namespace)
            func = namespace["process_data"]

            mock_run = MagicMock()
            mock_get_image = MagicMock(return_value="ghcr.io/user/my-pkg:latest")

            # Patch the lazy import to raise ImportError, and mock the fallback
            with (
                _without_full_install(),
                patch("hip_cargo.utils.config.get_container_image", mock_get_image),
                patch("hip_cargo.utils.runner.run_in_container", mock_run),
            ):
                func(
                    input_ms=Path("/data/input.ms"),
                    threshold=0.5,
                    output_dir=Path("/output"),
                    backend="auto",
                    always_pull_images=False,
                )

            mock_get_image.assert_called_once_with("my-pkg")
            mock_run.assert_called_once()
            call_kwargs = mock_run.call_args
            assert call_kwargs[1]["image"] == "ghcr.io/user/my-pkg:latest"
            assert call_kwargs[1]["backend"] == "auto"

    @pytest.mark.integration
    def test_native_backend_reraises_import_error(self):
        """With backend='native', ImportError should propagate instead of falling back."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)
            cab_file = _write_cab_with_image(tmpdir)
            output_file = tmpdir / "process_data.py"
            generate_function(cab_file, output_file=output_file)

            code = output_file.read_text()

            namespace = {}
            exec(compile(code, str(output_file), "exec"), namespace)
            func = namespace["process_data"]

            with (
                _without_full_install(),
                pytest.raises(ImportError),
            ):
                func(
                    input_ms=Path("/data/input.ms"),
                    backend="native",
                    always_pull_images=False,
                )

    @pytest.mark.integration
    def test_no_container_url_raises_runtime_error(self):
        """When get_container_image returns None, should raise RuntimeError."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)
            cab_file = _write_cab_with_image(tmpdir)
            output_file = tmpdir / "process_data.py"
            generate_function(cab_file, output_file=output_file)

            code = output_file.read_text()

            namespace = {}
            exec(compile(code, str(output_file), "exec"), namespace)
            func = namespace["process_data"]

            mock_get_image = MagicMock(return_value=None)

            with (
                _without_full_install(),
                patch("hip_cargo.utils.config.get_container_image", mock_get_image),
                pytest.raises(RuntimeError, match="No Container URL"),
            ):
                func(
                    input_ms=Path("/data/input.ms"),
                    backend="auto",
                    always_pull_images=False,
                )


class TestGenerateCabsImageResolution:
    """Test that generate_cabs resolves image from package metadata."""

    @pytest.mark.integration
    def test_generate_cabs_resolves_image_from_metadata(self):
        """generate_cabs should resolve image from hip-cargo's own metadata."""
        from hip_cargo.core.generate_cabs import generate_cabs

        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)
            cab_dir = tmpdir / "cabs"
            cab_dir.mkdir()

            cli_module = Path("src/hip_cargo/cli/generate_cabs.py")
            generate_cabs([cli_module], output_dir=cab_dir)

            cab_file = cab_dir / "generate_cabs.yml"
            assert cab_file.exists()

            with open(cab_file) as f:
                data = yaml.safe_load(f)

            cab_def = data["cabs"]["generate_cabs"]
            # hip-cargo has a Container URL, so image should be present
            assert "image" in cab_def
            assert "ghcr.io/" in cab_def["image"]

    @pytest.mark.integration
    def test_generate_cabs_image_override(self):
        """--image flag should override resolved image."""
        from hip_cargo.core.generate_cabs import generate_cabs

        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)
            cab_dir = tmpdir / "cabs"
            cab_dir.mkdir()

            cli_module = Path("src/hip_cargo/cli/generate_cabs.py")
            generate_cabs(
                [cli_module],
                output_dir=cab_dir,
                image="custom.registry.io/team/pkg:v2.0",
            )

            cab_file = cab_dir / "generate_cabs.yml"
            with open(cab_file) as f:
                data = yaml.safe_load(f)

            cab_def = data["cabs"]["generate_cabs"]
            assert cab_def["image"] == "custom.registry.io/team/pkg:v2.0"


def _load_generated(cab_file: Path, tmp_path: Path) -> Callable[..., None]:
    """Generate the CLI module for ``cab_file`` and return its function."""
    output_file = tmp_path / f"{cab_file.stem}.py"
    generate_function(cab_file, output_file=output_file)
    namespace: dict[str, Any] = {}
    exec(compile(output_file.read_text(), str(output_file), "exec"), namespace)
    return namespace[cab_file.stem]


def _core_module(core: MagicMock, name: str = "process_data") -> dict[str, MagicMock]:
    """sys.modules entries that make ``my_pkg.core.<name>.<name>`` resolve to ``core``."""
    module = MagicMock()
    setattr(module, name, core)
    return {"my_pkg": MagicMock(), "my_pkg.core": MagicMock(), f"my_pkg.core.{name}": module}


class TestFallbackScope:
    """Only a missing install may send ``--backend auto`` to the container (#120)."""

    @pytest.mark.integration
    def test_import_error_raised_by_the_core_run_propagates(self, tmp_path: Path) -> None:
        """An ImportError from inside the run is a real error, not a missing install."""
        func = _load_generated(_write_cab_with_image(tmp_path), tmp_path)
        core = MagicMock(side_effect=ModuleNotFoundError("No module named 'optional_dep'"))
        mock_run = MagicMock()

        with (
            patch.dict("sys.modules", _core_module(core)),
            patch("hip_cargo.utils.runner.run_in_container", mock_run),
            pytest.raises(ModuleNotFoundError, match="optional_dep"),
        ):
            func(input_ms=Path("/data/input.ms"), backend="auto", always_pull_images=False)

        core.assert_called_once()
        mock_run.assert_not_called()

    @pytest.mark.integration
    def test_a_broken_import_inside_the_package_is_raised_not_run_in_a_container(self, tmp_path: Path) -> None:
        """A renamed symbol in the package's own code is a bug, so ``auto`` must not hide it."""
        func = _load_generated(_write_cab_with_image(tmp_path), tmp_path)
        broken = ImportError("cannot import name 'helper' from 'my_pkg.utils'", name="my_pkg.utils")
        mock_run = MagicMock()

        with (
            patch.object(sys, "meta_path", [_RaisingFinder(broken), *sys.meta_path]),
            patch("hip_cargo.utils.runner.run_in_container", mock_run),
            pytest.raises(ImportError, match="helper"),
        ):
            func(input_ms=Path("/data/input.ms"), backend="auto", always_pull_images=False)

        mock_run.assert_not_called()

    @pytest.mark.integration
    def test_the_fallback_reports_why_native_execution_failed(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """A nameless ImportError (e.g. numba refusing its NumPy) still falls back, but says so."""
        func = _load_generated(_write_cab_with_image(tmp_path), tmp_path)
        unusable = ImportError("Numba needs NumPy 2.3 or less")
        mock_run = MagicMock()

        with (
            patch.object(sys, "meta_path", [_RaisingFinder(unusable), *sys.meta_path]),
            patch("hip_cargo.utils.config.get_container_image", MagicMock(return_value="img:latest")),
            patch("hip_cargo.utils.runner.run_in_container", mock_run),
        ):
            func(input_ms=Path("/data/input.ms"), backend="auto", always_pull_images=False)

        mock_run.assert_called_once()
        assert "Numba needs NumPy 2.3 or less" in capsys.readouterr().err

    @pytest.mark.integration
    def test_a_parameter_named_typer_still_falls_back(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        """The fallback message must not call ``.echo`` on a user value that shadows the module."""
        cab = {
            "cabs": {
                "process_data": {
                    "info": "Process input data",
                    "command": "my_pkg.core.process_data.process_data",
                    "image": "ghcr.io/user/my-pkg:latest",
                    "inputs": {"typer": {"dtype": "str", "info": "A parameter that shadows the module"}},
                    "outputs": {},
                }
            }
        }
        cab_file = tmp_path / "process_data.yml"
        cab_file.write_text(yaml.safe_dump(cab, sort_keys=False))
        func = _load_generated(cab_file, tmp_path)
        mock_run = MagicMock()

        with (
            _without_full_install(),
            patch("hip_cargo.utils.config.get_container_image", MagicMock(return_value="img:latest")),
            patch("hip_cargo.utils.runner.run_in_container", mock_run),
        ):
            func(typer="user-value", backend="auto", always_pull_images=False)

        assert mock_run.call_args.args[1] == {"typer": "user-value"}
        assert "numpy" in capsys.readouterr().err

    @pytest.mark.integration
    def test_import_error_from_remote_preflight_still_falls_back(self, tmp_path: Path) -> None:
        """A missing fsspec backend surfaces in the preflight, before any work: fall back."""
        func = _load_generated(_write_cab_with_image(tmp_path), tmp_path)
        core = MagicMock()
        mock_run = MagicMock()

        with (
            patch.dict("sys.modules", _core_module(core)),
            patch(
                "hip_cargo.utils.runner.preflight_remote_must_exist",
                MagicMock(side_effect=ImportError("Install s3fs to access S3")),
            ),
            patch("hip_cargo.utils.config.get_container_image", MagicMock(return_value="img:latest")),
            patch("hip_cargo.utils.runner.run_in_container", mock_run),
        ):
            func(input_ms=Path("/data/input.ms"), backend="auto", always_pull_images=False)

        core.assert_not_called()
        mock_run.assert_called_once()

    @pytest.mark.integration
    def test_core_receives_every_parameter_by_name(self, tmp_path: Path) -> None:
        func = _load_generated(_write_cab_with_image(tmp_path), tmp_path)
        core = MagicMock()

        with patch.dict("sys.modules", _core_module(core)):
            func(
                input_ms=Path("/data/input.ms"),
                threshold=0.7,
                output_dir=Path("/output"),
                backend="auto",
                always_pull_images=False,
            )

        core.assert_called_once_with(input_ms=Path("/data/input.ms"), threshold=0.7, output_dir=Path("/output"))

    @pytest.mark.integration
    def test_a_parameter_named_image_reaches_the_container_unchanged(self, tmp_path: Path) -> None:
        """The resolved container image must not overwrite a user parameter called ``image``."""
        cab = {
            "cabs": {
                "process_data": {
                    "info": "Process input data",
                    "command": "my_pkg.core.process_data.process_data",
                    "image": "ghcr.io/user/my-pkg:latest",
                    "inputs": {"image": {"dtype": "str", "info": "A user-facing image name"}},
                    "outputs": {},
                }
            }
        }
        cab_file = tmp_path / "process_data.yml"
        cab_file.write_text(yaml.safe_dump(cab, sort_keys=False))
        func = _load_generated(cab_file, tmp_path)
        mock_run = MagicMock()

        with (
            _without_full_install(),
            patch("hip_cargo.utils.config.get_container_image", MagicMock(return_value="ghcr.io/user/my-pkg:latest")),
            patch("hip_cargo.utils.runner.run_in_container", mock_run),
        ):
            func(image="user-value", backend="auto", always_pull_images=False)

        params = mock_run.call_args.args[1]
        assert params == {"image": "user-value"}
        assert mock_run.call_args.kwargs["image"] == "ghcr.io/user/my-pkg:latest"


@pytest.mark.integration
@pytest.mark.parametrize(
    "command",
    [
        "params",
        "image",
        "exc",
        "preflight",
        "get_container_image",
        "run_in_container",
        pytest.param(
            "typer",
            marks=pytest.mark.skipif(
                sys.version_info >= (3, 14),
                reason="3.14 evaluates annotations lazily, after the command has rebound typer (PEP 649)",
            ),
        ),
    ],
)
def test_a_command_named_like_a_wrapper_local_still_dispatches(command: str, tmp_path: Path) -> None:
    """The wrapper refers to itself by name, so its locals must not reuse that name."""
    cab = {
        "cabs": {
            command: {
                "info": "Command whose name matches a local in the generated body",
                "command": f"my_pkg.core.{command}.{command}",
                "image": "ghcr.io/user/my-pkg:latest",
                "inputs": {"x": {"dtype": "int", "info": "A value"}},
                "outputs": {},
            }
        }
    }
    cab_file = tmp_path / f"{command}.yml"
    cab_file.write_text(yaml.safe_dump(cab, sort_keys=False))
    # Ruff must accept the module: on failure the generator warns and keeps unformatted code.
    with warnings.catch_warnings():
        warnings.simplefilter("error", UserWarning)
        func = _load_generated(cab_file, tmp_path)

    core = MagicMock()
    mock_preflight = MagicMock()
    with (
        patch.dict("sys.modules", _core_module(core, name=command)),
        patch("hip_cargo.utils.runner.preflight", mock_preflight),
    ):
        func(x=3, backend="auto", always_pull_images=False)
    mock_preflight.assert_called_once_with(func, {"x": 3})
    core.assert_called_once_with(x=3)

    mock_run = MagicMock()
    with (
        _without_full_install(),
        patch("hip_cargo.utils.config.get_container_image", MagicMock(return_value="img:latest")),
        patch("hip_cargo.utils.runner.run_in_container", mock_run),
    ):
        func(x=3, backend="auto", always_pull_images=False)
    assert mock_run.call_args.args == (func, {"x": 3})
    assert mock_run.call_args.kwargs["image"] == "img:latest"
