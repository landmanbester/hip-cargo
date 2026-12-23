"""Typer option handling for generated CLI signatures."""

import inspect
from copy import copy
from typing import Annotated, Callable, get_args, get_origin

import typer

from hip_cargo.utils.types import MS, URI, Directory, File, ListFloat, ListInt, ListStr, _split_list_str, parse_list_str


def _list_str_option(ctx: typer.Context, param: typer.CallbackParam, value: list[str] | None) -> list[str]:
    """Validate each occurrence before a command can act on a partial list."""
    source = ctx.get_parameter_source(param.name)
    if source is not None and source.name == "ENVIRONMENT":
        # Typer splits multi-value environment variables on whitespace.
        # Go back to the scalar so names can still contain spaces.
        return parse_list_str(param.resolve_envvar_value(ctx))
    if value is None:
        # Typer normalises [] back to None for an omitted option. Older
        # versions require a sequence from callbacks even in this case.
        return []
    if source is not None and source.name == "COMMANDLINE":
        if len(value) != 1:
            raise typer.BadParameter("Use this option once with a comma-separated list.")
        return parse_list_str(value[0])
    return parse_list_str(value)


def _typer_parameter(param: inspect.Parameter) -> inspect.Parameter:
    """Give Typer concise help and let it collect every ListStr occurrence."""
    if get_origin(param.annotation) is not Annotated:
        return param
    annotation, *metadata = get_args(param.annotation)
    dtype = annotation
    args = get_args(dtype)
    if len(args) == 2 and type(None) in args:
        dtype = args[0] if args[1] is type(None) else args[1]
    is_list = get_origin(dtype) is list
    if is_list and get_args(dtype):
        dtype = get_args(dtype)[0]
    if dtype not in (File, Directory, MS, URI, ListInt, ListFloat, ListStr):
        return param

    for index, item in enumerate(metadata):
        if not isinstance(item, typer.models.OptionInfo):
            continue
        option = metadata[index] = copy(item)
        if option.metavar is None:
            option.metavar = f"<{dtype.__name__}>"
        default = param.default
        if not is_list and dtype is ListStr and option.parser is parse_list_str and option.callback is None:
            # A scalar option silently drops all but the last occurrence before
            # its parser runs. A list option delivers every occurrence together.
            annotation = list[str] | None if default is None else list[str]
            option.parser = None
            option.callback = _list_str_option
            if isinstance(default, str):
                default = _split_list_str(default)
        return param.replace(annotation=Annotated[(annotation, *metadata)], default=default)
    return param


def configure_typer_options(func: Callable) -> None:
    """Adapt the signature Typer inspects while leaving the original annotations intact."""
    try:
        signature = inspect.signature(func)
    except NameError:
        # Python 3.14 can defer a forward reference until inspection.
        return
    params = [_typer_parameter(p) for p in signature.parameters.values()]
    if any(new is not old for new, old in zip(params, signature.parameters.values())):
        func.__signature__ = signature.replace(parameters=params)
