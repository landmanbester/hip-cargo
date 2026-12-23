from typing import Annotated

import typer

from hip_cargo import StimelaMeta, stimela_cab


@stimela_cab(
    name="yaml_emission_demo",
    info="Fixture command exercising signed defaults and colons in info fields.",
)
def yaml_emission_demo(
    neg_int: Annotated[
        int,
        typer.Option(
            help="A negative integer default.",
        ),
        StimelaMeta(
            metadata={"tunable": True},
        ),
    ] = -1,
    neg_float: Annotated[
        float,
        typer.Option(
            help="A negative float default.",
        ),
    ] = -1.5,
    pos_int: Annotated[
        int,
        typer.Option(
            help="A positive integer default.",
        ),
    ] = 7,
    colon_single: Annotated[
        str,
        typer.Option(
            help="Antenna 1: plot only this antenna.",
        ),
    ] = "a",
    colon_multi: Annotated[
        str,
        typer.Option(
            help="Antenna 1: plot only this antenna. Defaults to all of them.",
        ),
    ] = "b",
    apostrophe_colon: Annotated[
        str,
        typer.Option(
            help="Note: don't quote this. It has a second sentence.",
        ),
    ] = "c",
) -> None:
    """
    Fixture command exercising signed defaults and colons in info fields.
    """
    params = dict(
        neg_int=neg_int,
        neg_float=neg_float,
        pos_int=pos_int,
        colon_single=colon_single,
        colon_multi=colon_multi,
        apostrophe_colon=apostrophe_colon,
    )

    from hip_cargo.utils.runner import preflight  # noqa: E402

    # Check the extras this run needs and remote must_exist URIs before any work.
    preflight(yaml_emission_demo, params)
    from fixture_pkg.core.yaml_emission_demo import yaml_emission_demo as yaml_emission_demo_core  # noqa: E402

    yaml_emission_demo_core(**params)
