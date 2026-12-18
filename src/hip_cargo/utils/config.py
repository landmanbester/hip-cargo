"""Read a package's container image and its container fallback settings."""

import importlib
import importlib.util
import types
import warnings
from functools import reduce
from operator import getitem
from pathlib import Path

# Where a package's image version file sits, and the key it holds the image under, are a contract
# with hip-cargo-plugins, which writes the file; generate-cabs points every cab at both.
IMAGE_VERSION_FILE_IN_PACKAGE = Path("cabs", "image-version.yml")


def _load_settings_module(import_name: str, module: str) -> types.ModuleType | None:
    """Import ``<import_name>.<module>``, or return None if the package or the module is absent.

    An import failure inside the module itself propagates.
    """
    module_name = f"{import_name}.{module}"
    try:
        return importlib.import_module(module_name)
    except ModuleNotFoundError as exc:
        if exc.name in (import_name, module_name):
            return None
        raise


def get_image_key(import_name: str) -> str:
    """Return the key the image version file holds a package's image under.

    Args:
        import_name: Python import name of the package (e.g. 'pfb_imaging').

    Returns:
        The dotted key, ``vars.<import_name>.image``, as a cab's ``_use`` names it.
    """
    return f"vars.{import_name}.image"


def _warn_about_fallback_settings(legacy_module: types.ModuleType, import_name: str) -> None:
    """Warn about GPU or RUN_ARGS_* left in _container_image.py, where the container fallback ignores them."""
    settings = [name for name in vars(legacy_module) if name == "GPU" or name.startswith("RUN_ARGS_")]
    if settings:
        warnings.warn(
            f"{import_name}/_container_image.py sets {', '.join(settings)}, which hip-cargo no longer "
            f"reads there. Move them to {import_name}/_fallback_container.py.",
            UserWarning,
            stacklevel=3,
        )


def _describe_missing_image_version_file(image_version_file: Path, package_name: str) -> str:
    """Return the error for a checkout without its image version file, with the commands that write it.

    Only a checkout can lack the file, since every build carries one, so the package sits at
    ``<checkout>/src/<package>``.
    """
    checkout = image_version_file.parents[3]
    return (
        f"No {image_version_file.name} found at {image_version_file}. "
        "Please run one of the following commands to fix it.\n"
        f"They assume {package_name} is an editable install from the checkout at {checkout}:\n"
        "\n"
        "  # From the checkout, when the dev group (and so hip-cargo-plugins) is installed:\n"
        f"  cd {checkout} && hip-cargo-plugins git-hook\n"
        "\n"
        "  # Otherwise (for example, an environment synced without the dev group):\n"
        f"  cd {checkout} && uv sync --reinstall-package {package_name}\n"
        "\n"
        "  # Otherwise, with pip:\n"
        f"  pip install --no-deps -e {checkout}\n"
    )


def _read_image_reference(image_version_file: Path, import_name: str) -> str:
    """Read the image reference, ``registry/name:version``, from a package's image version file.

    Raises:
        ValueError: If the file doesn't hold the image under :func:`get_image_key`'s key, with its
            registry, name and version.
    """
    # Imported here, since every generated CLI imports this module at startup.
    import yaml

    image_key = get_image_key(import_name)
    image_version_data = yaml.safe_load(image_version_file.read_text())
    try:
        image = reduce(getitem, image_key.split("."), image_version_data)
        return f"{image['registry']}/{image['name']}:{image['version']}"
    except (KeyError, TypeError) as exc:
        raise ValueError(
            f"{image_version_file} does not have the shape hip-cargo-plugins writes: "
            f"{image_key}, with registry, name and version."
        ) from exc


def get_container_image(package_name: str, package_import_name: str | None = None) -> str | None:
    """Return the image reference that a package's cabs and container fallback use.

    Reads the installed image version file, ``<package>/cabs/image-version.yml``, which
    hip-cargo-plugins writes, so it works from any directory. A released package that still defines
    ``CONTAINER_IMAGE`` in ``<package>/_container_image.py`` gets that instead, with a warning if
    the module also sets the fallback's ``GPU`` or ``RUN_ARGS_*``, which belong in
    ``<package>/_fallback_container.py``.

    Args:
        package_name:
            The distribution name of the package (e.g. 'pfb-imaging').
            By default hyphens are converted to underscores to determine the name of the module to import.
        package_import_name:
            The name of the module to import (e.g. 'pfb_imaging').
            If not provided, it is derived from `package_name` by replacing hyphens with underscores.

    Returns:
        The image reference, ``registry/name:tag``, or None if the package is not installed.

    Raises:
        FileNotFoundError: If the package has no image version file, with the commands that write
            it again.
        ValueError: If the image version file doesn't have the shape hip-cargo-plugins writes.
    """
    if package_import_name is not None:
        pkg = package_import_name
    else:
        pkg = package_name.replace("-", "_")
    spec = importlib.util.find_spec(pkg)
    if spec is None:
        return None

    # Released packages name their image in CONTAINER_IMAGE, which always matches the installed
    # release, so it is read first: the file, which git ignores, may be stale. Remove this read once
    # the released downstream packages (pfb-imaging, meerkat-beams, pfb-model-spec and smoove)
    # have released versions that use the image version file.
    legacy_module = _load_settings_module(pkg, "_container_image")
    if legacy_module is not None:
        _warn_about_fallback_settings(legacy_module, pkg)
        legacy_image = getattr(legacy_module, "CONTAINER_IMAGE", None)
        if legacy_image is not None:
            return legacy_image

    package_dir = Path(next(iter(spec.submodule_search_locations)))
    image_version_file = package_dir / IMAGE_VERSION_FILE_IN_PACKAGE
    if not image_version_file.is_file():
        raise FileNotFoundError(_describe_missing_image_version_file(image_version_file, package_name))
    return _read_image_reference(image_version_file, pkg)


def get_container_gpu(import_name: str) -> bool | str:
    """Return a package's declared GPU passthrough setting.

    Reads the ``GPU`` constant from the optional ``<import_name>._fallback_container``.

    Args:
        import_name: Python import name of the package (e.g. 'kremetart').

    Returns:
        The ``GPU`` value (True/False or a string spec), or False if the
        package declares none.
    """
    mod = _load_settings_module(import_name, "_fallback_container")
    if mod is None:
        return False
    return getattr(mod, "GPU", False)


def get_container_run_args(import_name: str, runtime: str) -> list[str]:
    """Return a package's declared extra run-args for a container runtime.

    Reads the ``RUN_ARGS_<RUNTIME>`` constant (e.g. ``RUN_ARGS_APPTAINER``)
    from the optional ``<import_name>._fallback_container``.

    Args:
        import_name: Python import name of the package.
        runtime: Container runtime name (docker/podman/apptainer/singularity).

    Returns:
        A list of extra arguments, or an empty list if none are declared.

    Raises:
        TypeError: If the declared ``RUN_ARGS_<RUNTIME>`` is not a list/tuple
            (e.g. a bare string), which would otherwise be silently split into
            characters and produce a broken container command.
    """
    mod = _load_settings_module(import_name, "_fallback_container")
    if mod is None:
        return []
    const_name = f"RUN_ARGS_{runtime.upper()}"
    value = getattr(mod, const_name, [])
    if not isinstance(value, (list, tuple)):
        raise TypeError(
            f"{const_name} in {import_name}._fallback_container must be a list of strings, "
            f"got {type(value).__name__}: {value!r}"
        )
    return list(value)
