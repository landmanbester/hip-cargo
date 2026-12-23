from typing import Annotated, Literal

import typer

from hip_cargo import Directory, StimelaMeta, parse_upath, stimela_cab, stimela_output


@stimela_cab(
    name="init",
    info="Initialize a new hip-cargo project with scaffolding and Stimela cab support.",
)
@stimela_output(
    dtype="Directory",
    name="project-dir",
    info="Output directory for the generated project.",
    must_exist=True,
    metadata={"rich_help_panel": "Outputs"},
)
def init(
    project_name: Annotated[
        str,
        typer.Option(
            ...,
            help="Hyphenated project name (e.g. my-project).",
            rich_help_panel="Inputs",
        ),
    ],
    github_user: Annotated[
        str,
        typer.Option(
            ...,
            help="GitHub username or organization.",
            rich_help_panel="Inputs",
        ),
    ],
    description: Annotated[
        str,
        typer.Option(
            help="Short project description.",
            rich_help_panel="Inputs",
        ),
    ] = "A Python project",
    author_name: Annotated[
        str | None,
        typer.Option(
            help="Author name (auto-detected from git config if omitted).",
            rich_help_panel="Inputs",
        ),
    ] = None,
    author_email: Annotated[
        str | None,
        typer.Option(
            help="Author email (auto-detected from git config if omitted).",
            rich_help_panel="Inputs",
        ),
    ] = None,
    cli_command: Annotated[
        str | None,
        typer.Option(
            help="CLI entry point name (derived from project-name if omitted).",
            rich_help_panel="Inputs",
        ),
    ] = None,
    initial_version: Annotated[
        str,
        typer.Option(
            help="Starting version string.",
            rich_help_panel="Inputs",
        ),
    ] = "0.0.0",
    license_type: Annotated[
        Literal["MIT", "Apache-2.0", "BSD-3-Clause"],
        typer.Option(
            help="License type.",
            rich_help_panel="Inputs",
        ),
    ] = "MIT",
    cli_mode: Annotated[
        Literal["single", "multi"],
        typer.Option(
            help="CLI mode: single (one command) or multi (subcommands).",
            rich_help_panel="Inputs",
        ),
    ] = "multi",
    default_branch: Annotated[
        str,
        typer.Option(
            help="Default git branch name.",
            rich_help_panel="Inputs",
        ),
    ] = "main",
    auto_changelog: Annotated[
        bool,
        typer.Option(
            help="Enable git-cliff changelog generation and conventional commit enforcement via pre-commit.",
            rich_help_panel="Inputs",
        ),
    ] = False,
    update_cabs: Annotated[
        bool,
        typer.Option(
            help="Include the GitHub App workflow that resets cab image tags on merge.",
            rich_help_panel="Inputs",
        ),
    ] = True,
    project_dir: Annotated[
        Directory | None,
        typer.Option(
            parser=parse_upath,
            help="Output directory for the generated project.",
            rich_help_panel="Outputs",
        ),
        StimelaMeta(
            must_exist=True,
        ),
    ] = None,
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
) -> None:
    """
    Initialize a new hip-cargo project with scaffolding and Stimela cab support.
    """
    params = dict(
        project_name=project_name,
        github_user=github_user,
        description=description,
        author_name=author_name,
        author_email=author_email,
        cli_command=cli_command,
        initial_version=initial_version,
        license_type=license_type,
        cli_mode=cli_mode,
        default_branch=default_branch,
        auto_changelog=auto_changelog,
        update_cabs=update_cabs,
        project_dir=project_dir,
    )

    if backend == "native" or backend == "auto":
        # Only a missing install falls back to the container, so only the
        # imports and the pre-flight are guarded; the core call is not.
        try:
            from hip_cargo.utils.runner import preflight  # noqa: E402

            # Check the extras this run needs and remote must_exist URIs before any work.
            preflight(init, params)
            from hip_cargo.core.init import init as init_core  # noqa: E402
        except ImportError as exc:
            # A failed import from this package is a bug, not a missing install.
            if backend == "native" or (exc.name or "").split(".")[0] == "hip_cargo":
                raise
            typer.echo(f"Cannot run natively ({exc!r}); falling back to a container.", err=True)
        else:
            init_core(**params)
            return

    # Resolve container image from installed package metadata
    from hip_cargo.utils.config import get_container_image  # noqa: E402
    from hip_cargo.utils.runner import run_in_container  # noqa: E402

    image = get_container_image("hip-cargo")
    if image is None:
        raise RuntimeError("No Container URL in hip-cargo metadata.")

    run_in_container(
        init,
        params,
        image=image,
        backend=backend,
        always_pull_images=always_pull_images,
    )
