"""Generate Python function signatures from Stimela cab definitions."""

from typing import Any, Optional

from hip_cargo.utils.types import LIST_DTYPE_PARSERS

# Custom Stimela types that need NewType declarations
CUSTOM_STIMELA_TYPES = {"File", "Directory", "MS", "URI"}

# Mapping from stimela dtype to ListType NewType name
STIMELA_DTYPE_TO_LIST_TYPE = {
    "List[int]": "ListInt",
    "List[float]": "ListFloat",
    "List[str]": "ListStr",
}

# Mapping from ListType name to parser function name
LIST_TYPE_PARSERS = {
    "ListInt": "parse_list_int",
    "ListFloat": "parse_list_float",
    "ListStr": "parse_list_str",
}


def extract_trailing_comment(text: str) -> tuple[str, str]:
    """
    Extract trailing comment from text (e.g., "  # noqa: E501").

    Args:
        text: Text that may contain a trailing comment

    Returns:
        Tuple of (text_without_comment, comment) where comment includes the "#"
        If no comment found, returns (text, "")
    """
    if not text:
        return text, ""

    # Look for "  #" pattern (double space before comment)
    if "  #" in text:
        comment_idx = text.rfind("  #")
        comment = text[comment_idx:]
        text_without = text[:comment_idx].rstrip()
        return text_without, comment

    return text, ""


def is_custom_type(dtype: str) -> bool:
    """
    Check if a dtype is a custom Stimela type.

    Args:
        dtype: Type string to check

    Returns:
        True if it's a custom type (File, MS, Directory, URI)
    """
    # Check base type and nested types
    for custom_type in CUSTOM_STIMELA_TYPES:
        if custom_type in dtype:
            return True
    return False


def extract_custom_types(dct: dict[str, Any]) -> set[str]:
    """
    Extract all custom types used in input parameters.

    Args:
        inputs: Dictionary of input parameters

    Returns:
        Set of custom type names used
    """
    custom_types = set()
    for param_def in dct.values():
        dtype = param_def.get("dtype", "str")
        for custom_type in CUSTOM_STIMELA_TYPES:
            if custom_type in str(dtype):
                custom_types.add(custom_type)
    return custom_types


def stimela_dtype_to_python_type(dtype: str) -> str:
    """
    Convert Stimela dtype to Python type hint string.

    Args:
        dtype: Stimela dtype (e.g., 'File', 'int', 'List[str]'). Custom path
            types (File, MS, etc.) are kept as-is.

    Returns:
        Python type hint as string
    """
    # Handle Optional types - unwrap and add | None
    if dtype.startswith("Optional[") and dtype.endswith("]"):
        inner = dtype[9:-1]
        inner_py = stimela_dtype_to_python_type(inner)
        return f"{inner_py} | None"

    # Handle List types - use lowercase 'list'
    if dtype.startswith("List["):
        inner_type = dtype[5:-1]  # Extract inner type
        inner_py = stimela_dtype_to_python_type(inner_type)
        return f"list[{inner_py}]"

    # Handle Tuple types - use lowercase 'tuple'
    if dtype.startswith("Tuple["):
        inner_types = dtype[6:-1]  # Extract inner types
        # Split by comma and convert each type
        inner_parts = [stimela_dtype_to_python_type(t.strip()) for t in inner_types.split(",")]
        return f"tuple[{', '.join(inner_parts)}]"

    # Map Stimela types to Python types
    type_map = {
        "str": "str",
        "int": "int",
        "float": "float",
        "bool": "bool",
        "URL": "str",
    }

    if dtype in CUSTOM_STIMELA_TYPES:
        return dtype

    return type_map.get(dtype, "str")


def extract_info_string(info: Any) -> str:
    """
    Extract info string from cab definition.

    Args:
        info: Info field (can be string or dict/list)

    Returns:
        Clean info string
    """
    if isinstance(info, str):
        return info.strip()
    elif isinstance(info, (list, dict)):
        # Sometimes info is multi-line stored as list or dict
        if isinstance(info, list):
            return " ".join(str(line).strip() for line in info)
        else:
            # Extract the actual info from dict structure
            return str(info).strip()
    else:
        return ""


def split_info_at_periods(info: str) -> str:
    """
    Split info string at periods to create multi-line help text.

    This helps avoid long line issues in generated code.

    Args:
        info: Info string to split

    Returns:
        Info string with newlines after periods
    """
    if not info:
        return info

    # Split at ". " (period followed by space) to preserve sentence boundaries
    # This avoids splitting on periods in numbers like "1.5" or file extensions
    sentences = []
    current = ""
    i = 0

    while i < len(info):
        current += info[i]
        # Check if we hit a period followed by space (or end of string)
        if info[i] == "." and (i + 1 >= len(info) or info[i + 1] == " "):
            # Found end of sentence
            sentence = current.strip()
            if sentence:
                sentences.append(sentence)
            current = ""
            # Skip the space after the period
            if i + 1 < len(info) and info[i + 1] == " ":
                i += 1
        i += 1

    # Add any remaining text
    remaining = current.strip()
    if remaining:
        sentences.append(remaining)

    # Join with newlines
    return "\n".join(sentences)


def _format_value_multiline(value: Any, indent_level: int) -> str:
    """Format a single value for inclusion in multi-line dict/call output."""
    if isinstance(value, dict):
        return format_dict_multiline(value, indent_level)
    if isinstance(value, list):
        item_strs = []
        for item in value:
            if isinstance(item, dict):
                item_repr = format_dict_multiline(item, indent_level + 1)
            elif isinstance(item, bool):
                item_repr = "True" if item else "False"
            elif isinstance(item, str):
                item_repr = f'"{item}"'
            elif item is None:
                item_repr = "None"
            else:
                item_repr = str(item)
            item_strs.append(item_repr)
        return "[" + ", ".join(item_strs) + "]"
    if isinstance(value, bool):
        return "True" if value else "False"
    if isinstance(value, str):
        return f'"{value}"'
    if value is None:
        return "None"
    return str(value)


def format_dict_multiline(d: dict[str, Any], indent_level: int = 0) -> str:
    """
    Format a dictionary with each item on a new line and trailing commas.

    This creates ruff-compatible formatting for nested dictionaries.

    Args:
        d: Dictionary to format
        indent_level: Current indentation level (for recursion)

    Returns:
        Formatted dictionary string
    """
    if not d:
        return "{}"

    indent = "    " * indent_level
    next_indent = "    " * (indent_level + 1)

    lines = ["{"]
    for key, value in d.items():
        key_str = f'"{key}"' if isinstance(key, str) else str(key)
        value_str = _format_value_multiline(value, indent_level + 1)
        lines.append(f"{next_indent}{key_str}: {value_str},")

    lines.append(f"{indent}}}")
    return "\n".join(lines)


def format_stimela_meta_call(meta: dict[str, Any], indent_level: int = 0) -> str:
    """
    Format a stimela metadata mapping as a ``StimelaMeta(...)`` call.

    Keys become keyword arguments; nested dicts stay as dict literals (they are
    re-frozen at runtime by ``StimelaMeta.__init__``). Produces ruff-compatible
    output with one kwarg per line and trailing commas.

    Args:
        meta: Mapping of stimela metadata fields.
        indent_level: Current indentation level.

    Returns:
        Formatted ``StimelaMeta(...)`` call string.
    """
    if not meta:
        return "StimelaMeta()"

    indent = "    " * indent_level
    next_indent = "    " * (indent_level + 1)

    lines = ["StimelaMeta("]
    for key, value in meta.items():
        value_str = _format_value_multiline(value, indent_level + 1)
        lines.append(f"{next_indent}{key}={value_str},")
    lines.append(f"{indent})")
    return "\n".join(lines)


def _escape_help(text: str) -> str:
    """Escape a help/info fragment for emission inside a double-quoted literal.

    Backslashes must be escaped before quotes, and raw control characters
    would otherwise break out of the generated string literal.
    """
    return text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t")


def generate_parameter_signature(
    param_name: str, param_def: dict[str, Any], policies: Optional[dict[str, Any]] = None
) -> str:
    """
    Generate parameter signature for a single parameter using Annotated style.

    Args:
        param_name: Parameter name (will be sanitized)
        param_def: Parameter definition from cab
        policies: Global policies (can be overridden by param policies)

    Returns:
        Parameter signature string
    """
    # Sanitize parameter name (replace hyphens with underscores)
    py_param_name = param_name.replace("-", "_")

    dtype = param_def.get("dtype", "str")
    info_raw = param_def.get("info", "")
    info = extract_info_string(info_raw) if info_raw else ""
    required = param_def.get("required", False)
    default = param_def.get("default")
    choices = param_def.get("choices")

    # Check if this is a comma-separated list type (List[int], List[float], List[str])
    # These use dedicated ListType NewTypes with parser functions
    # Unwrap Optional[...] for the lookup since Optional[List[int]] should use ListInt too
    is_optional = dtype.startswith("Optional[") and dtype.endswith("]")
    lookup_dtype = dtype[9:-1] if is_optional else dtype
    list_type_name = STIMELA_DTYPE_TO_LIST_TYPE.get(lookup_dtype)
    if list_type_name:
        py_type = f"{list_type_name} | None" if is_optional else list_type_name
        # Normalize legacy comma-separated string defaults to lists so the
        # generated signature carries a real list default (issue #82)
        if isinstance(default, str):
            default = LIST_DTYPE_PARSERS[lookup_dtype](default)
    else:
        # Determine Python type normally
        py_type = stimela_dtype_to_python_type(dtype)

    # Extract trailing comment before splitting
    info, trailing_comment = extract_trailing_comment(info)

    # Split info at periods to avoid long lines (after all modifications)
    info = split_info_at_periods(info)

    # Check if this is a custom type that needs a parser
    needs_parser = is_custom_type(dtype)

    # If there are choices, use Literal type instead
    uses_literal = False
    if choices:
        uses_literal = True
        # Format choices for Literal
        choices_formatted = ", ".join(repr(c) if isinstance(c, str) else str(c) for c in choices)
        py_type = f"Literal[{choices_formatted}]"
        if is_optional:
            py_type += " | None"
        needs_parser = False  # Literal types don't need parser

    # Format default value for Python code
    def format_default(val):
        # Handle boolean first (before int check, since bool is subclass of int)
        if isinstance(val, bool):
            return "True" if val else "False"
        elif val is None:
            return "None"
        elif isinstance(val, (int, float)):
            return str(val)
        elif isinstance(val, str):
            # Check if this is a numeric string and dtype is numeric
            if dtype in ["int", "float"]:
                try:
                    # Try to parse as float (handles scientific notation)
                    float_val = float(val)
                    # If dtype is int, convert to int
                    if dtype == "int":
                        return str(int(float_val))
                    else:
                        return str(float_val)
                except (ValueError, TypeError):
                    # Not a valid number, treat as string
                    pass
            # Regular string — repr escapes quotes/backslashes/newlines safely
            return repr(val)
        elif isinstance(val, list):
            return "[" + ", ".join(format_default(v) for v in val) + "]"
        else:
            return str(val)

    # Check if info contains newlines (for proper help text formatting)
    has_newlines = "\n" in info

    # Build the Typer annotation (Annotated style)
    # ALWAYS use multi-line format with trailing commas to ensure ruff preserves the style

    lines_out = []
    lines_out.append(f"    {py_param_name}: Annotated[")
    lines_out.append(f"        {py_type},")

    # Determine parser: list types use their own parser, custom path types
    # use parse_upath so the CLI accepts local paths or remote URIs.
    parser_str = None
    if list_type_name:
        parser_str = LIST_TYPE_PARSERS[list_type_name]
    elif needs_parser:
        parser_str = "parse_upath"

    # Build typer.Option with arguments on separate lines
    if required:
        lines_out.append("        typer.Option(")
        lines_out.append("            ...,")
        if parser_str:
            lines_out.append(f"            parser={parser_str},")
    else:
        lines_out.append("        typer.Option(")
        if parser_str:
            lines_out.append(f"            parser={parser_str},")

    # Add help text (handle multi-line info)
    if has_newlines:
        # Split info by newlines and quote each sentence
        info_lines = info.split("\n")
        # Escape quotes in each line
        info_lines_escaped = [_escape_help(line) for line in info_lines]

        # First line starts with help=
        # Add space at end of each line except the last for proper concatenation
        if len(info_lines_escaped) > 1:
            lines_out.append(f'            help="{info_lines_escaped[0]} "')
            # Subsequent lines (except last) also need trailing space
            for line in info_lines_escaped[1:-1]:
                lines_out.append(f'                 "{line} "')
            # Last line has no trailing space and ends with comma, plus optional comment
            if trailing_comment:
                lines_out.append(f'                 "{info_lines_escaped[-1]}",{trailing_comment}')
            else:
                lines_out.append(f'                 "{info_lines_escaped[-1]}",')
        else:
            if trailing_comment:
                lines_out.append(f'            help="{info_lines_escaped[0]}",{trailing_comment}')
            else:
                lines_out.append(f'            help="{info_lines_escaped[0]}",')
    else:
        # Single-line help text
        info_escaped = _escape_help(info)
        if trailing_comment:
            lines_out.append(f'            help="{info_escaped}",{trailing_comment}')
        else:
            lines_out.append(f'            help="{info_escaped}",')

    # Add rich_help_panel if present in metadata
    param_metadata = param_def.get("metadata", {})
    rich_help_panel = param_metadata.get("rich_help_panel")
    if rich_help_panel:
        lines_out.append(f'            rich_help_panel="{rich_help_panel}",')

    lines_out.append("        ),")

    # Build stimela metadata dict for non-standard fields
    stimela_meta = {}

    # Anything in param_def["metadata"] other than rich_help_panel rides as
    # StimelaMeta(metadata={...}) so it round-trips back into the type hint
    # (e.g. metadata.tunable).
    extra_metadata = {k: v for k, v in param_metadata.items() if k != "rich_help_panel"}
    if extra_metadata:
        stimela_meta["metadata"] = extra_metadata

    # Fields that are handled by typer.Option or inferred from type hints
    handled_fields = {
        "info",  # becomes help= in typer.Option
        "dtype",  # inferred from type hint (unless overridden)
        "required",  # handled by default=... in typer.Option
        "default",  # handled by function default value
        "choices",  # handled by Literal type
        "metadata",  # split above: rich_help_panel → typer.Option, rest → StimelaMeta(metadata=...)
    }

    # Check if dtype needs explicit override (can't be inferred from type hint alone)
    # This happens when the type hint is generic (like str or Path) but dtype is specific (like File)
    # Skip for ListType NewTypes — their dtype is inferred from the type name
    if dtype not in ["str", "int", "float", "bool"] and not list_type_name:
        # Normalize comparison: strip Optional/None wrappers and lowercase generics
        normalized_py_type = py_type.replace(" | None", "").replace("list[", "List[").replace("tuple[", "Tuple[")
        normalized_py_type = normalized_py_type.replace("dict[", "Dict[")
        normalized_dtype = dtype
        if normalized_dtype.startswith("Optional[") and normalized_dtype.endswith("]"):
            normalized_dtype = normalized_dtype[9:-1]
        normalized_dtype = normalized_dtype.replace("list[", "List[").replace("tuple[", "Tuple[")
        normalized_dtype = normalized_dtype.replace("dict[", "Dict[")

        # Check if the actual dtype differs from what we'd infer from py_type
        if normalized_py_type != normalized_dtype and not uses_literal:
            # Need to preserve explicit dtype
            stimela_meta["dtype"] = dtype

    # Check policies - only add if they contain non-standard fields
    if "policies" in param_def:
        policies_dict = param_def["policies"]
        # Standard policies that can be inferred: positional (from required), repeat (from List)
        non_standard_policies = {k: v for k, v in policies_dict.items() if k not in ["positional", "repeat"]}
        if non_standard_policies:
            stimela_meta["policies"] = non_standard_policies

    # Add all other arbitrary fields from param_def
    for key, value in param_def.items():
        if key not in handled_fields and key != "policies":
            stimela_meta[key] = value

    # If there are stimela metadata fields, emit a StimelaMeta(...) call
    if stimela_meta:
        # Format with multi-line style and trailing commas for ruff compatibility
        stimela_call_str = format_stimela_meta_call(stimela_meta, indent_level=2)
        lines_out.append(f"        {stimela_call_str},")

    # Add closing bracket and default if applicable
    if default is not None and not required:
        default_val = format_default(default)
        lines_out.append(f"    ] = {default_val},")
    elif not required:
        # No default provided, use None for optional
        if " | None" not in py_type:
            # Need to go back and fix the type
            lines_out[1] = f"        {py_type} | None,"
        lines_out.append("    ] = None,")
    else:
        lines_out.append("    ],")

    return "\n".join(lines_out)


def _local_name(name: str, func_name: str) -> str:
    """Return ``name``, suffixed with ``_`` if it would shadow the wrapper function."""
    return f"{name}_" if name == func_name else name


def _import_helper(module: str, name: str, func_name: str) -> str:
    """Import a hip-cargo helper, aliased if its name is the wrapper's own."""
    local = _local_name(name, func_name)
    alias = f" as {local}" if local != name else ""
    return f"from {module} import {name}{alias}  # noqa: E402"


def generate_function_body(cab_def: dict[str, Any], inputs: dict[str, Any], outputs: dict[str, Any]) -> list[str]:
    """
    Generate the function body: build the parameters once, then dispatch.

    The parameters are collected into a single ``params`` dict, which feeds the
    pre-flight, the core call and (when the cab has an image) the container
    fallback. Binding it before anything else also means a later local cannot
    shadow a parameter, e.g. the resolved container ``image``.

    When the cab has an image, only the pre-flight and the imports are guarded
    by ``except ImportError``: those are how a missing install shows up, and
    neither has side effects. The pre-flight (``hip_cargo.utils.runner.preflight``)
    reads package metadata to check the ``[full]`` extra and any extra a parameter
    set for this run declares with ``requires_extra``, then checks the fsspec
    backend of each remote URI; importing ``core/`` catches the rest, including a
    package's own module-level checks. The core call runs
    outside the ``try``, so an ``ImportError`` raised during the run propagates
    instead of silently re-running the command in a container. An ``ImportError``
    whose ``name`` lies in the command's own package (a renamed symbol, a deleted
    module) is re-raised as well: that is a bug, not a missing install. A missing
    dependency names the dependency, and fsspec's missing-backend error has no
    ``name``, so both still fall back, and the caught exception is printed to
    stderr so an unexpected container run (e.g. a dependency that raises a
    nameless ``ImportError`` when installed but unusable) can be diagnosed.

    Args:
        cab_def: Cab definition dictionary
        inputs: Input parameters dictionary
        outputs: Output parameters dictionary (non-implicit only)

    Returns:
        List of code lines for the function body
    """
    has_image = bool(cab_def.get("image"))
    func_name = cab_def.get("_name", "").replace("-", "_")

    # Format is: module.path.function_name
    command = cab_def.get("command", "")
    command_parts = command.split(".")
    import_path = ".".join(command_parts[:-1])
    core_func_name = command_parts[-1]

    # The body refers to the wrapper by name, so its own locals must not reuse it.
    params_var = _local_name("params", func_name)
    image_var = _local_name("image", func_name)
    exc_var = _local_name("exc", func_name)
    typer_var = _local_name("typer", func_name)
    preflight_var = _local_name("preflight", func_name)
    image_fn = _local_name("get_container_image", func_name)
    run_fn = _local_name("run_in_container", func_name)

    param_names = [name.replace("-", "_") for name in [*inputs, *outputs]]
    lines = []
    if param_names:
        lines.append(f"    {params_var} = dict(")
        lines.extend(f"        {name}={name}," for name in param_names)
        lines.append("    )")
    else:
        lines.append(f"    {params_var} = {{}}")
    lines.append("")

    # The pre-flight raises ImportError when an extra this run needs, or the
    # fsspec backend of a remote URI, is missing, so it belongs with the guarded
    # imports. It runs first, so a missing extra is reported by name.
    def dispatch_imports(indent: str) -> list[str]:
        return [
            f"{indent}{_import_helper('hip_cargo.utils.runner', 'preflight', func_name)}",
            "",
            f"{indent}# Check the extras this run needs and remote must_exist URIs before any work.",
            f"{indent}{preflight_var}({func_name}, {params_var})",
            f"{indent}from {import_path} import {core_func_name} as {core_func_name}_core  # noqa: E402",
        ]

    if not has_image:
        lines.extend(dispatch_imports("    "))
        lines.append(f"    {core_func_name}_core(**{params_var})")
        return lines

    # Derive distribution name from command: "pfb_imaging.core.grid.grid" → "pfb-imaging"
    own_package = command.split(".")[0]
    dist_name = own_package.replace("_", "-") if command else ""

    lines.append("    if backend == 'native' or backend == 'auto':")
    lines.append("        # Only a missing install falls back to the container, so only the")
    lines.append("        # imports and the pre-flight are guarded; the core call is not.")
    lines.append("        try:")
    lines.extend(dispatch_imports("            "))
    lines.append(f"        except ImportError as {exc_var}:")
    lines.append("            # A failed import from this package is a bug, not a missing install.")
    lines.append(f"            if backend == 'native' or ({exc_var}.name or '').split('.')[0] == '{own_package}':")
    lines.append("                raise")
    # A parameter or the command itself named typer shadows the module here.
    if "typer" in param_names or func_name == "typer":
        typer_import = "import typer" if typer_var == "typer" else f"import typer as {typer_var}"
        lines.append(f"            {typer_import}  # the name typer is shadowed in this function")
    reason = f'f"Cannot run natively ({{{exc_var}!r}}); falling back to a container."'
    lines.append(f"            {typer_var}.echo({reason}, err=True)")
    lines.append("        else:")
    lines.append(f"            {core_func_name}_core(**{params_var})")
    lines.append("            return")
    lines.append("")
    lines.append("    # Resolve container image from installed package metadata")
    lines.append(f"    {_import_helper('hip_cargo.utils.config', 'get_container_image', func_name)}")
    lines.append(f"    {_import_helper('hip_cargo.utils.runner', 'run_in_container', func_name)}")
    lines.append("")
    lines.append(f'    {image_var} = {image_fn}("{dist_name}")')
    lines.append(f"    if {image_var} is None:")
    lines.append(f'        raise RuntimeError("No Container URL in {dist_name} metadata.")')
    lines.append("")
    lines.append(f"    {run_fn}(")
    lines.append(f"        {func_name},")
    lines.append(f"        {params_var},")
    lines.append(f"        image={image_var},")
    lines.append("        backend=backend,")
    lines.append("        always_pull_images=always_pull_images,")
    lines.append("    )")

    return lines
