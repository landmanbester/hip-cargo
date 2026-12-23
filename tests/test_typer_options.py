"""Runtime behaviour of the options emitted by generate-function."""

import re
from typing import Annotated, get_args

import pytest
import typer
from typer.testing import CliRunner

from hip_cargo import (
    MS,
    URI,
    Directory,
    File,
    ListFloat,
    ListInt,
    ListStr,
    StimelaMeta,
    parse_list_float,
    parse_list_int,
    parse_list_str,
    parse_upath,
    stimela_cab,
)
from hip_cargo.utils.runner import _extras_for_params

app = typer.Typer(add_completion=False, context_settings={"auto_envvar_prefix": "HC_TEST"})


@app.command()
@stimela_cab(name="demo", info="Render some files")
def demo(
    paths: Annotated[ListStr | None, typer.Option(parser=parse_list_str)] = None,
    names: Annotated[ListStr, typer.Option(parser=parse_list_str, envvar="HC_TEST_EXPLICIT")] = ["a,b", " c "],
    labels: Annotated[
        ListStr, typer.Option(parser=parse_list_str), StimelaMeta(metadata={"requires_extra": "labels"})
    ] = "a, b",
    image: Annotated[File | None, typer.Option(parser=parse_upath)] = None,
    root: Annotated[Directory | None, typer.Option(parser=parse_upath)] = None,
    ms: Annotated[MS | None, typer.Option(parser=parse_upath)] = None,
    uri: Annotated[URI | None, typer.Option(parser=parse_upath)] = None,
    indices: Annotated[ListInt | None, typer.Option(parser=parse_list_int)] = None,
    weights: Annotated[ListFloat | None, typer.Option(parser=parse_list_float)] = None,
    files: Annotated[list[File] | None, typer.Option(parser=parse_upath)] = None,
    other: Annotated[File | None, typer.Option(parser=parse_upath, metavar="CUSTOM")] = None,
) -> None:
    print("called", paths, names, labels, [str(f) for f in files or []])


def _plain(output: str) -> str:
    """Typer on GitHub Actions inserts ANSI styling inside flags and metavars."""
    return re.sub(r"\x1b\[[0-9;]*m", "", output)


@pytest.mark.parametrize("value", ["", " ", "a,", ",b", "a,,b", "a,  ,b"])
def test_list_str_rejects_empty_items(value: str) -> None:
    result = CliRunner().invoke(app, ["--paths", value])
    assert result.exit_code == 2
    output = _plain(result.output)
    assert "--paths" in output and "Empty list items" in output
    assert "called" not in output


@pytest.mark.parametrize(
    "args", [["--paths", "a", "--paths", "b"], ["--paths=a,b", "--paths=c"], ["--names=a", "--names=b"]]
)
def test_list_str_rejects_repeated_options(args: list[str]) -> None:
    result = CliRunner().invoke(app, args)
    assert result.exit_code == 2
    output = _plain(result.output)
    assert args[0].split("=")[0] in output and "comma-separated" in output
    assert "called" not in output


def test_list_str_preserves_defaults_and_other_list_options() -> None:
    runner = CliRunner()
    result = runner.invoke(app, [])
    assert result.exit_code == 0, result.output
    assert "called None ['a,b', ' c '] ['a', 'b'] []" in result.output
    result = runner.invoke(app, ["--paths", "a, b", "--names=x,y", "--files", "one", "--files=two"])
    assert result.exit_code == 0, result.output
    assert "called ['a', 'b'] ['x', 'y'] ['a', 'b'] ['one', 'two']" in result.output
    assert _extras_for_params(demo, {"labels": ["a", "b"]}) == []
    assert _extras_for_params(demo, {"labels": ["x"]}) == ["labels"]
    option = get_args(demo.__annotations__["paths"])[1]
    assert option.parser is parse_list_str and option.callback is None and option.metavar is None


def test_list_str_checks_defaults_when_invoked() -> None:
    invalid = typer.Typer()

    @invalid.command()
    @stimela_cab(name="invalid", info="A legacy string default")
    def command(paths: Annotated[ListStr, typer.Option(parser=parse_list_str)] = "a,") -> None:
        print(paths)

    result = CliRunner().invoke(invalid, [])
    assert result.exit_code == 2
    output = _plain(result.output)
    assert "--paths" in output and "Empty list items" in output
    assert CliRunner().invoke(invalid, ["--paths=a"]).exit_code == 0


def test_short_help_for_all_custom_types() -> None:
    result = CliRunner().invoke(app, ["--help"])
    assert result.exit_code == 0, result.output
    output = _plain(result.output)
    assert "hip_cargo" not in output
    for name in ("File", "Directory", "MS", "URI", "ListInt", "ListFloat", "ListStr"):
        assert f"<{name}>" in output
    assert "CUSTOM" in output


@pytest.mark.parametrize("variable", ["HC_TEST_PATHS", "HC_TEST_EXPLICIT"])
def test_list_str_preserves_environment_values(variable: str) -> None:
    runner = CliRunner()
    result = runner.invoke(app, [], env={variable: "one  file, two"})
    assert result.exit_code == 0, result.output
    assert "['one  file', 'two']" in result.output
    assert runner.invoke(app, [], env={variable: "one,"}).exit_code == 2


def test_required_list_str() -> None:
    required = typer.Typer()

    @required.command()
    @stimela_cab(name="required", info="Required string list")
    def command(paths: Annotated[ListStr, typer.Option(..., parser=parse_list_str)]) -> None:
        print(paths)

    runner = CliRunner()
    assert runner.invoke(required, []).exit_code == 2
    assert runner.invoke(required, ["--paths=a", "--paths=b"]).exit_code == 2
    assert runner.invoke(required, ["--paths=a,b"]).output.strip() == "['a', 'b']"
