"""Core logic for generating Stimela cab definitions from Python modules."""

from pathlib import Path

import yaml

from hip_cargo.utils.config import IMAGE_VERSION_FILE_IN_PACKAGE, get_image_key
from hip_cargo.utils.introspector import format_info_fields, param_spec_to_cab_input, parse_module
from hip_cargo.utils.spec import CommandSpec

# Large width prevents YAML line wrapping, which would break trailing comments.
# YAML dumper would split long lines and lose the comment.
YAML_MAX_WIDTH = 10000

# Every cab takes its image from the image version file beside it, which hip-cargo-plugins
# writes, so stimela and the container fallback read the same file. (.) is the cab's own folder.
IMAGE_VERSION_INCLUDE = f"(.){IMAGE_VERSION_FILE_IN_PACKAGE.name}"


def generate_cabs(module: list[Path], output_dir: Path | None = None) -> None:
    """Generate Stimela cab definitions from Python modules.

    Args:
        module: List of Python module paths (e.g., "package/cli/command.py").
            Supports glob wildcards in filenames.
        output_dir: Directory where YAML cab files should be written.
            If None, prints to stdout.

    Raises:
        RuntimeError: If module paths are invalid or don't follow expected layout, or if a module's
            package still has the legacy ``_container_image.py``.
    """
    # glob if wildcard in module
    modlist = []
    for modpath in module:
        if not isinstance(modpath, Path):
            modpath = Path(modpath)
        if "*" in str(modpath):
            base_path = modpath.parent
            pattern = modpath.name
            modlist.extend([f for f in base_path.glob(pattern) if f.is_file() and not f.name.startswith("__")])
            if len(modlist) == 0:
                raise RuntimeError(f"No modules found matching {modpath}")
        else:
            if not modpath.is_file():
                raise RuntimeError(f"No module file found at {modpath}")
            modlist.append(modpath)

    _refuse_legacy_image_module(modlist)

    # User feedback
    for mod in modlist:
        print(f"Loading file: {mod}")

    print(f"Writing cabs to: {output_dir}")
    for module_path in modlist:
        module_spec = parse_module(module_path)

        for command in module_spec.commands:
            cab_def = _command_spec_to_cab_def(command)

            yaml_content = yaml.safe_dump(
                cab_def,
                default_flow_style=False,
                sort_keys=False,
                indent=2,
                width=YAML_MAX_WIDTH,
                # Otherwise non-ASCII (°, λ, μ) is escaped into a double-quoted
                # scalar, which no one wants to read in a cab (#116).
                allow_unicode=True,
            )
            yaml_content_formatted = format_info_fields(yaml_content)

            # format_info_fields rewrites the dumped YAML as text, so it can in
            # principle produce something unparseable. Fail here rather than
            # writing a cab stimela cannot load.
            try:
                yaml.safe_load(yaml_content_formatted)
            except yaml.YAMLError as exc:
                raise ValueError(
                    f"Generated cab YAML for '{command.name}' is not parseable. "
                    f"This is a hip-cargo bug — please report it with the CLI module that triggered it.\n{exc}"
                ) from exc

            if output_dir:
                output_dir = Path(output_dir)
                output_dir.mkdir(parents=True, exist_ok=True)
                output_file = output_dir / f"{command.name}.yml"
                with open(output_file, "w") as f:
                    f.write(yaml_content_formatted)
            else:
                print(yaml_content_formatted)


def _refuse_legacy_image_module(modules: list[Path]) -> None:
    """Refuse a package that still names its image in ``_container_image.py``, with the steps to migrate.

    Its cabs would take their image from the image version file and its container fallback from
    the legacy constant, so the two could run different images. The file is only looked for, never
    imported.

    Raises:
        RuntimeError: If the package of any module has ``_container_image.py``.
    """
    for module_path in modules:
        parts = module_path.parts
        # A module outside the src layout gets the layout error when its cab is built.
        if "src" not in parts[:-1]:
            continue
        src_index = parts.index("src")
        package = parts[src_index + 1]
        legacy_module = Path(*parts[: src_index + 2]) / "_container_image.py"
        if legacy_module.is_file():
            raise RuntimeError(
                f"{legacy_module} still names the package's image, but cabs now take theirs from the "
                f"image version file, {Path('src', package, IMAGE_VERSION_FILE_IN_PACKAGE)}, which hip-cargo-plugins "
                "writes, and the container fallback reads it too. Migrate the package first:\n"
                "  1. Adopt hip-cargo-plugins: build with hatchling, add the plugin to build-system.requires "
                "and the dev group, set registry and image-sources under "
                "[tool.hatch.build.hooks.image-version], add the image version file to .gitignore, and add "
                "ARG HIP_CARGO_PLUGINS_SKIP_IMAGE_VERSION_FILE=1 to the Dockerfile's install stage.\n"
                f"  2. Move GPU and RUN_ARGS_* to src/{package}/_fallback_container.py.\n"
                f"  3. Delete {legacy_module}.\n"
                '  4. Raise requires-python to ">=3.11".\n'
                "  5. Update tbump.toml, keeping only its changelog and uv lock steps, and the workflows: "
                "delete update-cabs.yml, take the derived-tag publish-container.yml from the template, and "
                "add the template ci.yml's cab check.\n"
                "  6. Regenerate the cabs.\n"
                "The migration section of hip-cargo's docs/wiki/container-execution.md has the details."
            )


def _command_spec_to_cab_def(command: CommandSpec) -> dict:
    """Render a :class:`CommandSpec` into the dict shape expected by ``yaml.safe_dump``.

    Encapsulates all cab-YAML-specific shaping: command-path derivation, output
    handling, the include form's image, input-vs-output disambiguation, and the
    final ``inputs``/``outputs`` ordering.
    """
    cab_body: dict = {"flavour": "python"}

    parts = command.module_path.parts
    try:
        src_index = parts.index("src")
    except ValueError:
        raise RuntimeError(
            f"Expected 'src' directory in module path, got: {command.module_path}\n"
            f"Module path should follow pattern: .../src/package/cli/module.py"
        )

    relative_path = Path(*parts[src_index + 1 :])
    rel_parts = list(relative_path.parts)
    try:
        cli_index = rel_parts.index("cli")
        rel_parts[cli_index] = "core"
    except ValueError:
        raise RuntimeError(
            f"Expected 'cli' directory in module path after 'src', got: {relative_path}\n"
            f"Module path should follow pattern: .../src/package/cli/module.py"
        )
    rel_parts[-1] = rel_parts[-1].replace(".py", "")
    rel_parts.append(command.name)
    cab_body["command"] = ".".join(rel_parts)

    outputs: dict = {}
    for decorator_name, decorator_content in command.decorators.items():
        if decorator_name == "stimela_cab":
            cab_body.update(decorator_content["kwargs"].copy())
        else:
            kwargs = decorator_content["kwargs"].copy()
            # Remove empty / comment-only info fields to avoid trailing whitespace in YAML.
            if "info" in kwargs:
                info_value = kwargs["info"]
                if isinstance(info_value, str):
                    info_stripped = info_value.strip()
                    if not info_stripped or info_stripped.startswith("#"):
                        del kwargs["info"]
            outputs[decorator_name] = kwargs
    cab_body["outputs"] = outputs

    package = rel_parts[0]
    cab_body["image"] = {"_use": get_image_key(package)}

    cab_body["inputs"] = {}
    for param_spec in command.params:
        if param_spec.name.replace("_", "-") in outputs:
            continue
        param_name, input_def = param_spec_to_cab_input(param_spec)
        if input_def.get("skip"):
            continue
        cab_body["inputs"][param_name.replace("_", "-")] = input_def

    # Move outputs to the end of the dict (insertion-order matters for YAML).
    cab_body["outputs"] = cab_body.pop("outputs")

    return {"_include": [IMAGE_VERSION_INCLUDE], "cabs": {command.name: cab_body}}
