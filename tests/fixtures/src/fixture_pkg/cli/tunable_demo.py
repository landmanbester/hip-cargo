from typing import Annotated, Literal

import typer

from hip_cargo import StimelaMeta, stimela_cab


@stimela_cab(
    name="tunable_demo",
    info="Fixture command exercising tunable parameter round-trip.",
)
def tunable_demo(
    n_iter: Annotated[
        int,
        typer.Option(
            help="Number of iterations.",
            rich_help_panel="Tuning",
        ),
        StimelaMeta(
            metadata={
                "tunable": True,
            },
        ),
    ] = 10,
    threshold: Annotated[
        float,
        typer.Option(
            help="Convergence threshold.",
            rich_help_panel="Tuning",
        ),
        StimelaMeta(
            metadata={
                "tunable": True,
            },
        ),
    ] = 0.001,
    label: Annotated[
        str,
        typer.Option(
            help="Run label.",
            rich_help_panel="Inputs",
        ),
    ] = "default",
    backend: Annotated[
        Literal["auto", "native", "apptainer", "singularity", "docker", "podman"],
        typer.Option(
            help="Execution backend.",
        ),
        StimelaMeta(
            skip=True,
        ),
    ] = "auto",
    always_pull_images: Annotated[
        bool,
        typer.Option(
            help="Always pull container images, even if cached locally.",
        ),
        StimelaMeta(
            skip=True,
        ),
    ] = False,
):
    """
    Fixture command exercising tunable parameter round-trip.
    """
    params = dict(
        n_iter=n_iter,
        threshold=threshold,
        label=label,
    )

    if backend == "native" or backend == "auto":
        # Only a missing install falls back to the container, so only the
        # imports and the pre-flight are guarded; the core call is not.
        try:
            from hip_cargo.utils.runner import preflight  # noqa: E402

            # Check the extras this run needs and remote must_exist URIs before any work.
            preflight(tunable_demo, params)
            from fixture_pkg.core.tunable_demo import tunable_demo as tunable_demo_core  # noqa: E402
        except ImportError as exc:
            # A failed import from this package is a bug, not a missing install.
            if backend == "native" or (exc.name or "").split(".")[0] == "fixture_pkg":
                raise
            typer.echo(f"Cannot run natively ({exc!r}); falling back to a container.", err=True)
        else:
            tunable_demo_core(**params)
            return

    # Resolve container image from installed package metadata
    from hip_cargo.utils.config import get_container_image  # noqa: E402
    from hip_cargo.utils.runner import run_in_container  # noqa: E402

    image = get_container_image("fixture-pkg")
    if image is None:
        raise RuntimeError("No Container URL in fixture-pkg metadata.")

    run_in_container(
        tunable_demo,
        params,
        image=image,
        backend=backend,
        always_pull_images=always_pull_images,
    )
