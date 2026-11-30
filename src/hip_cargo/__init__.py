"""hip-cargo: Tools for generating Stimela cab definitions."""

from upath import UPath

from hip_cargo.utils.config import get_container_image
from hip_cargo.utils.decorators import stimela_cab, stimela_output
from hip_cargo.utils.metadata import StimelaMeta
from hip_cargo.utils.types import (
    MS,
    URI,
    Directory,
    File,
    ListFloat,
    ListInt,
    ListStr,
    parse_list_float,
    parse_list_int,
    parse_list_str,
    parse_upath,
)

__version__ = "0.5.0rc1"
__all__ = [
    "get_container_image",
    "stimela_cab",
    "stimela_output",
    "StimelaMeta",
    "ListInt",
    "ListFloat",
    "ListStr",
    "UPath",
    "File",
    "Directory",
    "MS",
    "URI",
    "parse_list_int",
    "parse_list_float",
    "parse_list_str",
    "parse_upath",
]
