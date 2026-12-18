# hip-cargo

`hip-cargo` is an attempt to liberate developers from maintaining their packages in [`cult-cargo`](https://github.com/caracal-pipeline/cult-cargo).
The core concept boils down to maintaining a lightweight package that only installs the [`stimela`](https://github.com/caracal-pipeline/stimela) cabs required to run a linked and versioned containerized image of the package.
This makes it possible to install the package alongside `cult-cargo` and include cabs into recipes using the syntax
```yaml
_include:
  - (module.cabs)cab_name.yml
```
In principle, that's all there is to it.
The `hip-cargo` package does not dictate how you should go about structuring your package.
Instead, it serves as an example of how to design auto-documenting CLI interfaces using Typer with automated cab generation and containerisation.
It provides utilities to convert function signatures into `stimela` cabs (and vice versa) for packages that mimic its structure.

## Installation

```bash
pip install hip-cargo
```

See the [Development](#development) section for instructions on how to set up the development environment and make contributions.

> **Deep reference:** implemented behaviour is documented in the in-repo
> [LLM wiki](docs/wiki/index.md) — plain-markdown pages with per-page
> `last_verified_commit` stamps, written for agents and humans alike. This
> README stays a human quickstart; the wiki is the canonical detail layer.

## Key Principles

1. **Separate CLI from implementation**: Keep CLI modules lightweight with lazy imports. Keep them all in the `src/mypackage/cli` directory and define the CLI for each command in a separate file. Construct the main Typer app in `src/mypackage/cli/__init__.py` and register commands there.
2. **Separate cabs directory at same level as `cli`**: Use `hip-cargo generate-cabs` to auto-generate cabs into `src/mypackage/cabs/`. There should be a separate `src/mypackage/cli/mycommand.py` file corresponding to each cab.
3. **Single app, multiple commands**: Use one Typer app that registers all commands. If you need a separate app you might as well create a separate repository for it.
4. **Lazy imports**: Import heavy dependencies (NumPy, JAX, Dask) only when executing
5. **Linked GitHub package with container image**: Maintain an up to date `Dockerfile` that installs the full package and use **Docker** (or **Podman**) to upload the image to the GitHub Container registry. Link this to your GitHub repository.

## Quick Start
The following instructions provide a guide on how to structure a package for use with `hip-cargo`.
Note that `hip-cargo` itself follows exactly this structure and will be used as the running example throughout.
It provides three utility functions viz.

* `generate-cabs`: Generate cabs from Typer CLI definitions.
* `generate-function`: Generate a Typer CLI definition from a cab.
* `init`: Initialize and new project.

By default, `hip-cargo` installs a lightweight version of the package that only provides the CLI and the cab definitions required for using the linked container image with `stimela`.
Upon installation, an executable called `hip-cargo` is added to the `PATH`.
`hip-cargo` is a Typer command group containing multiple commands.
Available commands can be listed using
```bash
hip-cargo --help
```
This should print something like the following

![CLI Help](docs/cli-help.svg)

Documentation on each individual command can be obtained by calling help for the command e.g.
```bash
hip-cargo generate-cabs --help
```
The full package should be available as a container image on the [GitHub Container Registry](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry).
The `Dockerfile` for the project should install the full package, not the lightweight version.
Install it from `uv.lock` (`uv export --locked`, then `uv pip install --no-deps .`), as the scaffolded `Dockerfile` does, so the amd64 and arm64 images carry the versions CI tested rather than whatever each build resolves.
This is used to build the container image that is uploaded to the registry.
The image should be tagged with a version so that `stimela` knows how to match cab configuration to images.
The following versioning schema is proposed:

* use semantic versioning for releases
* use `latest` tag for `main`/`master` branch
* every image also carries a derived tag, `<version>-<hash>`, which hip-cargo-plugins works out from the files the image is built from, so each commit names its own image

This can all be automated with pre-commit hooks and GitHub actions.
Use pre-commit hooks to auto-generate cab definitions on each commit.
See the [publish-container](./.github/workflows/publish-container.yml) workflow for an example of how to set up GitHub Actions for automation.
We distinguish between two cases viz. initialising a project from scratch or converting an existing project.

### Using `hip-cargo` to initialise a project

The `hip-cargo init` command scaffolds a complete project with CI/CD pipelines, containerisation, pre-commit hooks, and Stimela cab support. Run it with:

```bash
hip-cargo init --project-name my-project --github-user myuser
```

This creates a ready-to-use project directory with:

- **src layout** with separate `cli/`, `core/`, and `cabs/` directories
- **pyproject.toml** (PEP 621 compliant) with hatchling as the build backend
- **GitHub Actions workflows** for CI, PyPI publishing, container publishing, and automated cab updates
- **Pre-commit hooks** for ruff formatting/linting and automatic cab regeneration
- **Dockerfile** for building container images uploaded to GitHub Container Registry
- **hip-cargo-plugins' build hook**, which names the image of each commit in a git-ignored image version file
- **tbump configuration** with hooks for version bumping and cab regeneration
- **License file** (MIT, Apache-2.0, or BSD-3-Clause)
- **An `onboard` command** that prints step-by-step instructions for completing CI/CD setup

The generated project includes an `onboard` command that guides you through the remaining setup steps:

```bash
cd my-project
uv run my_project onboard
```

This prints instructions for:

1. Creating a GitHub repository (with `gh` CLI)
2. Setting up PyPI trusted publishing (OIDC, no API keys needed)
3. Creating a GitHub environment for publishing
4. Configuring branch protection
5. Making your first release with `tbump`

It also explains how the project's container image is named and built, and what to do when an image is missing.

Once setup is complete, you can delete the onboard command and start adding your own commands following the same pattern.

#### Init options

| Option | Default | Description |
|--------|---------|-------------|
| `--project-name` | *required* | Hyphenated project name (e.g. `my-project`) |
| `--github-user` | *required* | GitHub username or organisation |
| `--description` | `"A Python project"` | Short project description |
| `--author-name` | *from git config* | Author name |
| `--author-email` | *from git config* | Author email |
| `--cli-command` | *from project name* | CLI entry point name |
| `--initial-version` | `0.0.0` | Starting version string |
| `--license-type` | `MIT` | License (MIT, Apache-2.0, BSD-3-Clause) |
| `--cli-mode` | `multi` | `single` (one command) or `multi` (subcommands) |
| `--default-branch` | `main` | Default git branch name |
| `--project-dir` | `./<project-name>/` | Output directory |

### Transitioning an existing package

To transition an existing package that already contains `stimela` cab definitions, it is probably easiest to manually create the required directory structure (see below) and to use the `generate-function` command to convert your cabs into CLI definitions. Do this for each cab separately and register the relevant commands in your CLI module's `__init__.py`. You might want to take a look at the [template](src/hip_cargo/templates/) files and copy the necessary files across (or initialize a new blank project and just use those). This is currently a manual process, we might add an automation script (or skill) to do this in the future. Further details are provided below.


## Package Structure

We recommend using [uv](https://docs.astral.sh/uv/) as the package manager and following a structure similar to that used in `hip-cargo`:

```
hip-cargo/
├── .github
│   ├── dependabot.yml
│   └── workflows
│       ├── ci.yml
│       ├── publish-container.yml
│       └── publish.yml
├── src
│   └── hip_cargo
│       ├── cabs                 # Generated cab definitions (YAML)
│       │   ├── __init__.py
│       │   ├── generate_cabs.yml
│       │   ├── generate_function.yml
│       │   └── image-version.yml    # Names the image; written by hip-cargo-plugins, ignored by git
│       ├── cli                  # Lightweight CLI wrappers
│       │   ├── __init__.py
│       │   ├── generate_cabs.py
│       │   └── generate_function.py
│       ├── core                 # Core implementations (lazy-loaded)
│       │   ├── __init__.py
│       │   ├── generate_cabs.py
│       │   └── generate_function.py
│       ├── recipes              # Stimela recipes for running commands via stimela
│       │   ├── __init__.py
│       │   └── gen_cabs.yml
│       └── utils                # Shared utilities
│           ├── __init__.py
│           ├── cab_to_function.py
│           ├── config.py        # Reads the image version file and the fallback settings
│           ├── decorators.py
│           ├── introspector.py
│           └── types.py         # File/Directory/MS/URI, ListInt/ListFloat/ListStr NewTypes + parsers
├── tests
│   ├── __init__.py
│   └── conftest.py
├── Dockerfile                   # For containerization
├── LICENSE                      # MIT or BSD3 license encouraged
├── .pre-commit-config.yaml      # You should use these if you don't already
├── .gitignore                   # make sure your .lock file is not ignored
├── pyproject.toml               # PEP 621 compliant
├── tbump.toml                   # this makes releases so much easier
└── README.md                    # project README

```

## Python CLI

`uv` expects your modules to live in `src/mypackage/`.
As an example, have a look at the [`generate-cabs`](./src/hip_cargo/cli/generate_cabs.py) command.

Each CLI module should be a separate file and all modules need to be registered as commands inside the CLI module. For `hip-cargo`, this is what it looks like [`src/hip_cargo/cli/__init__.py`](./src/hip_cargo/cli/__init__.py). You can register one or multiple commands here.

## Packaging
This is one of the core design principles.
The package `pyproject.toml` needs to be PEP 621 compliant, and it needs to enable a lightweight mode by default but also specify what the full dependencies are.
See `hip-cargo`'s [`pyproject.toml`](pyproject.toml) for an example.

## Container Images and GitHub Actions

For `stimela` to use your package in containerized environments, you should publish OCI container images to GitHub Container Registry [`ghcr.io`](https://docs.github.com/en/packages/learn-github-packages/introduction-to-github-packages). This section shows how to automate this with GitHub Actions.

### 1. Create a Dockerfile

Add a `Dockerfile` at the root of your repository. For example, see [`Dockerfile`](./Dockerfile).

### 2. Automate Cab Creation and Containerisation

You can automate cab generation using pre-commit hooks.
See [`.pre-commit-config.yaml`](./pre-commit-config.yaml) for an example. This calls `generate-cabs` directly to regenerate cab YAML for all commands in your CLI module.
The CLI source files are never modified during cab generation — only the YAML cab files are updated.
CI reruns the same hook and fails a pull request whose cabs don't match its CLI, printing the command that fixes them (`uv run pre-commit run generate-cabs --all-files`).

Every cab takes its image from the image version file, `src/<package>/cabs/image-version.yml`, which [hip-cargo-plugins](https://github.com/JSKenyon/hip-cargo-plugins) writes and git ignores:

```yaml
_include:
  - (.)image-version.yml
cabs:
  mycab:
    image:
      _use: vars.mypkg.image
```

The file names `<registry>/<name>:<version>-<hash>`, where the hash covers the files the image is built from, so each commit names the image built from its own sources.
The container fallback reads the same file, so `stimela` and the fallback always run the same image.
The `publish-container` workflow builds each commit's image under that tag (from `hip-cargo-plugins image-reference`) when it is missing, on every push to your default branch and on semantically versioned tags (this is where `tbump` is quite useful).
It moves `latest` to the default branch's tip, and adds the version (`X.Y.Z` and `X.Y`) at a release.
Pull requests build nothing.

#### Developer workflow for image tags

Feature branches leave the tag alone; coding agents should never change it.
Each commit names its own image in `src/<package>/cabs/image-version.yml`, which hip-cargo-plugins writes when the project is installed and whenever HEAD moves, and which git ignores.
To build the image of a feature branch, or of any commit, start the workflow by hand:

```bash
gh workflow run publish-container.yml --ref feat/x                 # the branch's tip
gh workflow run publish-container.yml -f commit=<full commit hash>  # any commit
```

For an image of every pushed commit, change the workflow's `branches: [main]` to `branches: ['**']`.
A run whose image nobody built fails at the pull, naming the image; either command above builds it.
For the CLI fallback only, you can also build it locally from the checkout, then run with that `--backend`:

```bash
hip-cargo-plugins build-context | docker build --tag "$(hip-cargo-plugins image-reference)" -
```

The file is rewritten at every commit and checkout, and at every merge, pull or rebase that changes something, but not by `git reset`, `git am` or the `--abort` of a rebase, cherry-pick or revert, which leave it naming the image of where HEAD was.
`git clean -fdX` and `git stash --all` delete it.
Either way, `hip-cargo-plugins git-hook`, run from the checkout, writes it again.

Packages made before hip-cargo 0.6.0 name their image in `_container_image.py`, which `generate-cabs` refuses, listing the steps to migrate (see [the wiki](docs/wiki/container-execution.md#migrating-a-package-to-060)).
Their released versions keep working: the container fallback still reads their `CONTAINER_IMAGE`.

### 3. Build and Push the Container Image Manually

If you need to build and push the container image without GitHub Actions (e.g. during initial setup or for debugging), you can do so directly from the command line.

First, authenticate with the GitHub Container Registry:

```bash
echo $GITHUB_TOKEN | docker login ghcr.io -u GITHUB_USERNAME --password-stdin
```

Build the image, tagging it with your repository name and version:

```bash
docker build -t ghcr.io/GITHUB_USERNAME/REPO_NAME:IMAGE_TAG .
```

Then you can test it locally using e.g.

```bash
docker run --rm -it ghcr.io/GITHUB_USERNAME/REPO_NAME:IMAGE_TAG /bin/bash
```

Push the image to GHCR:

```bash
docker push ghcr.io/GITHUB_USERNAME/REPO_NAME:IMAGE_TAG
```

You can also tag with a specific version:

```bash
docker tag ghcr.io/GITHUB_USERNAME/REPO_NAME:IMAGE_TAG ghcr.io/GITHUB_USERNAME/REPO_NAME:0.1.0
docker push ghcr.io/GITHUB_USERNAME/REPO_NAME:0.1.0
```

If you prefer **Podman** (no daemon required):

```bash
podman build -t ghcr.io/GITHUB_USERNAME/REPO_NAME:IMAGE_TAG .
podman push ghcr.io/GITHUB_USERNAME/REPO_NAME:IMAGE_TAG
```

If you need an **apptainer** or **singularity** image locally, first build and save the docker image and then convert it:

```bash
docker build -t mylocalimage:latest .
docker save mylocalimage:latest -o mylocalimage_local.tar
apptainer build mylocalimage_local.sif docker-archive://mylocalimage_local.tar
```

### 4. Link Container to GitHub Package

To associate the container image with your repository:

1. **Automatic linking**: If your workflow pushes to `ghcr.io/username/repository-name`, GitHub automatically creates a package linked to the repository.

2. **Manual linking** (if needed):
   - Go to your repository on GitHub
   - Navigate to the "Packages" section
   - Click on your container package
   - Click "Connect repository" in the sidebar
   - Select your repository from the dropdown

3. **Set package visibility**:
   - In the package settings, set visibility to "Public" for open-source projects
   - This allows `stimela` to pull images without authentication

### 5. Using the Container with `stimela`

Once published, users should be able to simply include the cab definitions in their recipes.
This only requires installing the lightweight version of the package, which depends on none of `stimela`, `cult-cargo` or `pydantic`, so it doesn't constrain them.
The exception is an environment that also needs Pydantic 2 (see [Installing alongside `stimela` and `cult-cargo` with Pydantic 2](#installing-alongside-stimela-and-cult-cargo-with-pydantic-2)).
Use the following syntax to include a cab in a recipe
```yaml
_include:
  - (mypackage.cabs)cab_name.yml
```

`stimela` will automatically pull the image the installed package's image version file names.
A cab file includes the image version file itself, but a recipe that includes a single section of one (`cab_name.yml::cabs.cab_name`) must include `(mypackage.cabs)image-version.yml` too, since a section include leaves the file's `vars` behind.
You could optionally provide `stimela` recipes inside your project (see `src/hip_cargo/recipes`, for example).
If the lightweight version if the package is installed it should be possible to run these recipes directly using the syntax

```python
stimela run 'mypackage.recipes::killer_recipe.yml' recipe_name option1=option1...
```

#### Installing alongside `stimela` and `cult-cargo` with Pydantic 2

The latest stable `stimela` (2.1.4) requires `pydantic<2`. Anything that needs Pydantic 2 in the same environment therefore conflicts with it. That includes the schemas `generate-schemas` emits (and `pydantic-ai`, which consumes them), as well as `fastapi` and `pydantic-settings`. See [caracal-pipeline/stimela#609](https://github.com/caracal-pipeline/stimela/issues/609).

Checked with `uv` on 2026-11-27 (Python 3.11):

| Requirements | Resolves to | Result |
|---|---|---|
| `stimela cult-cargo "pydantic>=2"` | stimela 1.8.4, cult-cargo 0.0.1 | Silently ancient |
| `--prerelease=allow stimela cult-cargo "pydantic>=2"` | stimela 2.2.0rc1, cult-cargo 0.3.0rc0, scabha 2.2.0rc4 | Broken: cult-cargo's cabs fail to load (`config error at cabs.pfb.degrid`, [cult-cargo#175](https://github.com/caracal-pipeline/cult-cargo/issues/175)). The fix is not in 0.3.0rc0. |
| `--prerelease=allow stimela cult-cargo "pydantic>=2" "scabha<2.2.0rc4"` | stimela 2.2.0rc1, cult-cargo 0.3.0rc0, scabha 2.2.0rc2 | Works |

So allow pre-releases and keep `scabha` below `2.2.0rc4`:

```bash
uv pip install --prerelease=allow stimela cult-cargo "scabha<2.2.0rc4" "pydantic>=2"
```

or, in a project's `pyproject.toml`:

```toml
[tool.uv]
prerelease = "allow"
constraint-dependencies = ["scabha<2.2.0rc4"]
```

Revisit this once `stimela` 2.2 and a `cult-cargo` release that includes the fix are out.
`hip-cargo generate-schemas` itself does not need Pydantic installed; only the code that imports the generated schemas does.

## Type Inference

`hip-cargo` automatically recognizes custom `stimela` types.
Import the path types (`File`, `Directory`, `MS`, `URI`) and list types (`ListInt`, `ListFloat`, `ListStr`) from `hip_cargo`.
See the [`generate-cabs` CLI module](./src/hip_cargo/cli/generate_cabs.py) for an example.

## Decorators

### `@stimela_cab`

Marks a function as a Stimela cab.

- `name`: Cab name
- `info`: Description
- `policies`: Optional dict of cab-level policies
- `**kwargs`: Additional cab metadata stored in `func.__stimela_cab_config__`

### `@stimela_output`

Defines a `stimela` output supporting the following fields:

- `name`: Output name (top level, one below `cabs`)
- `dtype`: Data type (File, Directory, MS, etc.)
- `info`: Help string
- `required`: Whether output is required (`default: False`)
- `implicit`: Just use what you would put in the cab definition for `stimela`
- `policies`: Parameter level policies provided as a `dict`. See `stimela` [docs](https://stimela.readthedocs.io/en/latest/reference/schema_ref.html)
- `must_exist`: Whether an output has to exist when the task finishes (`default: False`)
- `mkdir`: create the directory if it does not exist (`default: False`)
- `path_policies`: Path policies provided as a `dict`. See `stimela` [docs](https://stimela.readthedocs.io/en/latest/reference/schema_ref.html)

Note that the order is important if you want to implement a [roundtrip test](tests/test_roundtrip.py).

## Tunable parameters and `generate-schemas`

Some CLI parameters represent knobs that an LLM agent might want to tune — convergence thresholds, iteration counts, mode selectors. Mark these with `tunable: true` inside `StimelaMeta`'s `metadata` dict, alongside any other arbitrary metadata you want to ride through to the cab YAML:

```python
n_iter: Annotated[
    int,
    typer.Option(help="Number of iterations.", rich_help_panel="Tuning"),
    StimelaMeta(metadata={"tunable": True}),
] = 10,
```

Stimela has a finite set of allowed top-level fields on a parameter definition, so `tunable` lives inside `metadata` — the dedicated escape hatch — and rides through `generate-cabs` to the YAML's `metadata: {tunable: true}` entry.

Run `hip-cargo generate-schemas --module package/cli/*.py --output-dir src/package/schemas/` and one Pydantic file is emitted per command **with at least one tunable parameter**. The model contains only the tunable subset:

```python
"""Auto-generated by hip-cargo. Do not edit by hand."""

from pydantic import BaseModel, Field


class TunableDemoTunables(BaseModel):
    n_iter: int = Field(default=10, description="Number of iterations.")
    threshold: float = Field(default=0.001, description="Convergence threshold.")
```

These models are designed to be passed as `output_type` to a [`pydantic-ai`](https://ai.pydantic.dev/) agent so an LLM can emit structured, validated tuning proposals.
Code that imports them needs Pydantic 2. To install that next to `stimela` and `cult-cargo`, see [Installing alongside `stimela` and `cult-cargo` with Pydantic 2](#installing-alongside-stimela-and-cult-cargo-with-pydantic-2).

### Allowed tunable types

Tunable parameters must map cleanly to Pydantic. The supported types are:

- `int`, `float`, `str`, `bool`
- `Literal[...]`
- `ListInt`, `ListFloat`, `ListStr` (comma-separated list NewTypes)
- `list[int]`, `list[float]`, `list[str]`, `list[bool]`
- Any of the above optionally wrapped in `| None`

Anything else marked `tunable: true` raises a `TunableTypeError` at generation time. In particular: path types (`File`, `Directory`, `MS`, `URI`) and parameters with a typer `callback=` are rejected, since neither is reasonable to surface as agent input. Non-tunable parameters of any type are simply ignored by the schema generator.

### Relationship to `generate-cabs`

Both commands consume one shared intermediate representation (`hip_cargo.utils.spec`). You can run them independently — there's no required ordering — but both should be regenerated whenever your CLI signatures change. Generation is idempotent: running `generate-schemas` over an unchanged CLI module will not touch the existing schema file (byte-compare before write keeps mtimes stable).

## Container Fallback Execution

When a hip-cargo package is installed in lightweight mode (without heavy dependencies like NumPy, JAX, or Dask), CLI commands automatically fall back to running inside a container. This means users can run commands without installing the full dependency stack — they just need a container runtime.

The fallback is transparent. Before any work, a pre-flight reads the package metadata: every requirement of the `full` extra must be installed (a version `pyproject.toml` excludes only warns), and at least one must apply to this Python and platform. Then the core module is imported. If both succeed, the command runs natively. If either (or the remote-URI check, which imports any fsspec backend in use) fails with `ImportError`, the same CLI command is re-executed inside the container with `--backend native` to force native execution (avoiding infinite recursion). The container image is the one the package's image version file names, the same as its cabs. An `ImportError` raised while the command is running is a real error and propagates; it does not trigger the fallback.

A dependency that only some options need can live in its own extra. Declare it on those parameters, and the pre-flight checks it only when the option is set:

```python
phase_dir: Annotated[
    str | None,
    typer.Option(help="Rephase to this direction."),
    StimelaMeta(metadata={"requires_extra": "casacore"}),
] = None,
```

Every generated CLI function gets two additional options when the cab has a container image:

- `--backend`: Choose the execution backend — `auto` (default), `native`, `apptainer`, `singularity`, `docker`, or `podman`
- `--always-pull-images`: Force re-pull of the container image before execution

Volume mounts are resolved automatically from the function's type hints:
- Path-like parameters (File, Directory, MS) are detected and mounted
- Input parameters are mounted read-only, output parameters read-write
- Stimela path policies (`write_parent`, `access_parent`, `mkdir`) are respected
- Docker/podman run as the current user to avoid root-owned output files

### GPU passthrough and extra run-args

GPU-based packages can have the host GPU attached automatically on the
container-fallback path. A package opts in by declaring constants in its
`_fallback_container.py` (`src/<package>/_fallback_container.py`):

```python
GPU = True                  # True | False | "auto" | a device spec ("device=0,1")
RUN_ARGS_DOCKER = []        # extra `docker run` args, verbatim
RUN_ARGS_PODMAN = []        # extra `podman run` args
RUN_ARGS_APPTAINER = []     # extra `apptainer exec` args
RUN_ARGS_SINGULARITY = []   # extra `singularity exec` args
```

All are optional — with none declared, the fallback command is exactly as
before. `GPU` is translated per runtime: `--gpus` (docker), CDI
`--device nvidia.com/gpu=...` (podman; host needs `nvidia-ctk cdi generate`),
`--nv` (apptainer/singularity). The host's `CUDA_VISIBLE_DEVICES` is forwarded
into the container.

- `GPU = True` requests a GPU **unconditionally** (fails fast on a host without
  one, or without the NVIDIA Container Toolkit).
- `GPU = "auto"` requests one **only when** a GPU is detected and — for
  docker/podman — the NVIDIA Container Toolkit is present; otherwise it adds no
  GPU flags (today's behaviour).
- Explicit device specs (e.g. `device=0,1`) target docker and
  apptainer/singularity; on podman prefer `True`/`"auto"`/`"all"` since CDI uses
  a different device grammar.

Override per invocation with environment variables (no flag, no cab change):

- `HIP_CARGO_GPUS` — overrides the `GPU` constant (e.g. `HIP_CARGO_GPUS=none` to
  disable, `HIP_CARGO_GPUS=all` to force).
- `HIP_CARGO_RUN_ARGS` — extra args appended to whichever backend is active
  (shell-split).

These constants live only in `_fallback_container.py` — they are deliberately kept
out of the generated cab YAML, since Stimela manages its own container
execution.

## Remote URIs and object stores

`File`, `Directory`, `MS`, and `URI` are backed by
[`universal_pathlib.UPath`](https://github.com/fsspec/universal_pathlib),
so every path-typed parameter accepts either a local filesystem path or a
remote URI: `s3://bucket/key`, `gs://bucket/key`, `az://container/key`,
`http(s)://...`, plus any other scheme fsspec supports (`memory://`, `ftp://`,
etc.).

> **This is a property of the CLI, not of your command.** hip-cargo hands your
> core function a `UPath`. If the core implementation uses `os.path`, `open()`,
> `shutil` or a C library such as casacore, the command is still local-only,
> natively and in the container. Check `core/` before documenting remote-URI
> support for a command.

### Installing backends

hip-cargo's core install includes `fsspec` and `universal_pathlib`. Cloud
backends are optional extras — install only what you need:

```bash
pip install 'hip-cargo[s3]'       # AWS S3 / S3-compatible endpoints
pip install 'hip-cargo[gcs]'      # Google Cloud Storage
pip install 'hip-cargo[azure]'    # Azure Blob Storage
pip install 'hip-cargo[all]'      # all three
```

### Credentials

Native execution uses each SDK's standard credential chain — no hip-cargo
configuration. You already have the right setup if any of these work today:

- **AWS:** `AWS_*` env vars, `~/.aws/credentials`, IAM instance/role creds
- **GCS:** `GOOGLE_APPLICATION_CREDENTIALS`, `gcloud auth
  application-default login`, workload identity
- **Azure:** `AZURE_*` env vars, `az login`, managed identity

When hip-cargo falls back to container execution, it forwards the relevant
credentials automatically based on the schemes it detects in your
parameters:

| Scheme | Env vars forwarded | Config dir mounted (ro) |
|---|---|---|
| `s3` | `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN`, `AWS_PROFILE`, `AWS_REGION`, `AWS_DEFAULT_REGION`, `AWS_ENDPOINT_URL` | `~/.aws` (skipped if `AWS_SESSION_TOKEN` is set) |
| `gs` / `gcs` | `GOOGLE_APPLICATION_CREDENTIALS` | `~/.config/gcloud` + the keyfile |
| `az` / `abfs` / `adl` | `AZURE_STORAGE_ACCOUNT`, `AZURE_STORAGE_KEY`, `AZURE_STORAGE_CONNECTION_STRING`, `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_CLIENT_SECRET` | `~/.azure` |


### What about `must_exist`, `mkdir`, and `write_parent`?

For remote URIs, hip-cargo pre-flights `must_exist` with a single `exists()`
call before dispatch, failing fast on typos or missing objects. `mkdir`,
`write_parent`, and `access_parent` are skipped for remote URIs — they map
to local container mount logic that has no meaning on object stores. Local
paths keep their existing mount-driven semantics.

## Features

- Automatic type inference from Python type hints
- Support for Typer Arguments (positional) and Options
- Multiple outputs automatically added to function signature if they are not implicit
- List types with automatic `repeat: list` policy
- First-class comma-separated list types (`ListInt`, `ListFloat`, `ListStr`) with built-in parsers
- Proper handling of default values and required parameters
- Full roundtrip preservation of inline comments (e.g., `# noqa: E501`)
- Optional `{"stimela": {...}}` metadata dict in `Annotated` type hints for Stimela-specific fields
- Pydantic schema generation (`generate-schemas`) for the tunable subset of CLI parameters, suitable as `output_type` for `pydantic-ai` agents
- Project scaffolding with `hip-cargo init` including CI/CD, containerisation, and onboarding
- Container fallback execution with automatic volume mount resolution from type hints
- Support for apptainer, singularity, docker, and podman backends
- One image per commit, named in the package's image version file, shared by its cabs and its container fallback

## Quirks

### Comma-separated list types (`ListInt`, `ListFloat`, `ListStr`)

Typer (and Click underneath it) does not support variable-length lists as a single CLI option value.
For example, `--channels 1,2,3` cannot be directly typed as `list[int]` because Click sees the entire `1,2,3` as one string argument.

The standard Typer workaround is to repeat the flag (`--channel 1 --channel 2 --channel 3`), which maps to `list[int]` with Typer's `repeat` mechanism.
However, this is inconvenient for parameters that naturally take comma-separated values and results in a CLI interface that is different from the `stimela` interface.

`hip-cargo` solves this with dedicated `NewType` wrappers defined in `hip_cargo.utils.types`:

```python
from hip_cargo.utils.types import ListInt, parse_list_int

@stimela_cab(...)
def my_func(
    channels: Annotated[
        ListInt,
        typer.Option(parser=parse_list_int, help="Channel indices"),
    ],
):
    # channels is already list[int] at runtime — no manual splitting needed
    ...
```

- `ListInt`, `ListFloat`, and `ListStr` wrap `str` (so Typer sees a single string argument)
- Paired parser functions (`parse_list_int`, `parse_list_float`, `parse_list_str`) handle comma-splitting at the Click level, so the function body receives the already-parsed list
- The introspector maps these types to the correct Stimela dtypes (`List[int]`, `List[float]`, `List[str]`)
- The reverse generator (`generate-function`) automatically uses these types when it encounters a `List[int]`/`List[float]`/`List[str]` dtype in a cab YAML

### Custom Stimela types via `NewType`

Stimela has its own type system (`File`, `Directory`, `MS`, `URI`) that doesn't map 1:1 to Python types.
`hip-cargo` defines each one as a `typing.NewType` over `UPath` and exports them:

```python
from hip_cargo import MS, Directory, File, parse_upath
```

These `NewType`s serve double duty: they're valid Python type hints for Typer, and `hip-cargo` introspects the name to produce the correct Stimela dtype in the cab YAML.
For these types, you also need `parser=parse_upath` in the `typer.Option()`, so Click parses the string argument into a `UPath` (which accepts both local paths and remote URIs — see [Remote URIs and object stores](#remote-uris-and-object-stores)).
For a local path the `UPath` is also a `pathlib.Path`, so core modules that only handle local paths can annotate with `Path`. For a remote URI it is not, which is why the CLI annotation says `UPath`.

Modules generated before hip-cargo 0.5.0 declare these types locally as `NewType(..., Path)`. They still parse, since only the name matters to `generate-cabs`, but regenerating them switches to the shared definitions.

### Ruff formatting and `config_file`

The `generate-function` command runs `ruff check --fix` and `ruff format` on generated code.
Ruff infers first-party packages from the working directory, which affects import grouping (e.g., whether `import typer` and `from hip_cargo...` get a blank line between them).
When a `--config-file` is provided, `hip-cargo` runs ruff from the config file's parent directory so that first-party detection matches the target project rather than wherever `hip-cargo` happens to be invoked from.

## Development

This project uses:
- [uv](https://github.com/astral-sh/uv) for dependency management
- [ruff](https://github.com/astral-sh/ruff) for linting and formatting (core dependency — `generate-function` runs `ruff format` and `ruff check --fix` on generated code)
- [typer](https://typer.tiangolo.com/) for the CLI
- [git-cliff](https://git-cliff.org/) for `CHANGELOG` automation


### Setting Up Development Environment

```bash
# Clone the repository
git clone https://github.com/landmanbester/hip-cargo.git
cd hip-cargo

# Install dependencies with development tools. This also writes the image version file
# and adds hip-cargo-plugins' git hooks, which keep it current as HEAD moves.
uv sync --group dev --group test

# Install pre-commit hooks (recommended) — both the default pre-commit hook
# (runs formatters/linters) and the commit-msg hook (enforces conventional commits).
uv run pre-commit install --hook-type pre-commit --hook-type commit-msg
```

This will automatically run the hooks before each commit.
If any checks fail, the commit will be blocked until you fix the issues.

#### Running Hooks Manually

You can run the hooks manually on all files:

```bash
# Run on all files
uv run pre-commit run --all-files

# Run on staged files only
uv run pre-commit run
```

#### Updating Hook Versions

To update hook versions to the latest:

```bash
uv run pre-commit autoupdate
```

The ruff hooks are `local` hooks that run `uv run --no-sync ruff`, so they
always use the ruff in `uv.lock`; `autoupdate` leaves them alone.

### Manual Code Quality Checks

If you prefer to run checks manually without pre-commit:

```bash
# Format code
uv run ruff format .

# Check and auto-fix linting issues
uv run ruff check . --fix

# Run tests
uv run pytest -v

```

### Commit Message Convention

This project uses [Conventional Commits](https://www.conventionalcommits.org/) to enable automated changelog generation via [git-cliff](https://git-cliff.org/).

Every commit message should follow this format:

```
<type>: <description>

[optional body]
```

**Types:**

| Type | When to use | Changelog section |
|------|------------|-------------------|
| `feat` | New feature or capability | Added |
| `fix` | Bug fix | Fixed |
| `refactor` | Code change that neither fixes a bug nor adds a feature | Changed |
| `perf` | Performance improvement | Changed |
| `docs` | Documentation only | Documentation |
| `test` | Adding or updating tests | Testing |
| `ci` | CI/CD changes | CI |
| `deps` | Dependency updates | Dependencies |
| `chore` | Maintenance tasks (cab regeneration, formatting) | Miscellaneous |

**Examples:**

```bash
git commit -m "feat: add support for MS dtype in type inference"
git commit -m "fix: handle empty docstrings in introspector"
git commit -m "refactor: simplify generate_cabs output formatting"
git commit -m "docs: add container fallback section to README"
git commit -m "test: add roundtrip test for List types"
```

**Scoped commits** (optional): Use parentheses to specify the affected component:

```bash
git commit -m "feat(init): add --license-type option for BSD-3-Clause"
git commit -m "fix(runner): resolve volume mount for symlinked paths"
```

### Contributing Workflow


1. **Create a feature branch**:
   ```bash
   git checkout -b your-feature-name
   ```

2. **Leave the container image alone.** Never edit the image version file or a cab's `image:`. The maintainer builds feature-branch images on demand when needed (see [Developer workflow for image tags](#developer-workflow-for-image-tags)).

3. **Make your changes** and ensure tests pass:
   ```bash
   uv run pytest -v
   ```

4. **Commit using [conventional commit messages](#commit-message-convention)**:
   ```bash
   git add .
   git commit -m "feat: your feature description"
   # Pre-commit hooks run automatically
   ```

   The pre-commit hooks keep the CLI and corresponding cab definitions in sync, enforce code quality and conventional commits.

5. **Push and create a pull request**:
   ```bash
   git push origin your-feature-name
   ```

CI fails a pull request whose cabs don't match its CLI; run `uv run pre-commit run generate-cabs --all-files` and commit the result.
Once the PR is merged, the `publish-container` workflow builds the merge commit's image if its image sources changed, and moves `:latest` to it.

## License

MIT License
