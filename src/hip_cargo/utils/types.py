"""Custom types for comma-separated list parameters and URI paths."""

from typing import NewType

from upath import UPath

# Path-like parameter types. Generated CLIs import these from ``hip_cargo`` and
# pair them with ``parser=parse_upath``, so the annotation matches the value:
# a UPath, which is a pathlib.Path only for local paths.
File = NewType("File", UPath)
Directory = NewType("Directory", UPath)
MS = NewType("MS", UPath)
URI = NewType("URI", UPath)

ListInt = NewType("ListInt", str)
ListFloat = NewType("ListFloat", str)
ListStr = NewType("ListStr", str)


def parse_list_int(value: str | list[int]) -> list[int]:
    """Parse a comma-separated string into a list of integers.

    List values (e.g. an already-parsed default) pass through untouched,
    since typer applies the parser to defaults as well as CLI input.
    """
    if isinstance(value, list):
        return value
    return [int(x.strip()) for x in value.split(",")]


def parse_list_float(value: str | list[float]) -> list[float]:
    """Parse a comma-separated string into a list of floats.

    List values (e.g. an already-parsed default) pass through untouched.
    """
    if isinstance(value, list):
        return value
    return [float(x.strip()) for x in value.split(",")]


def _split_list_str(value: str) -> list[str]:
    """Split strings without validating defaults until the command runs."""
    return [item.strip() for item in value.split(",")]


def parse_list_str(value: str | list[str]) -> list[str]:
    """Parse a comma-separated string into a list of strings.

    List defaults retain their original spelling, including literal commas.

    Raises:
        typer.BadParameter: An item is empty or whitespace only.
    """
    items = value if isinstance(value, list) else _split_list_str(value)
    if any(not item.strip() for item in items):
        from typer import BadParameter

        raise BadParameter("Empty list items are not allowed.")
    return items


def parse_upath(value: str) -> UPath:
    """Parse a CLI string into a universal Path (local or remote URI)."""
    return UPath(value)


# Map stimela List dtypes to their comma-separated-string parsers. Shared by
# cab generation (introspector) and function generation (cab_to_function) so
# whitespace and element-casting semantics cannot drift between the two paths.
LIST_DTYPE_PARSERS = {
    "List[int]": parse_list_int,
    "List[float]": parse_list_float,
    "List[str]": parse_list_str,
}
