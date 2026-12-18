# AGENTS.md - Project Context for AI Coding Agents

## Project Overview

**hip-cargo** is a lightweight tool for generating Stimela cab definitions from Python functions decorated with type hints. The project prioritizes **simplicity and minimalism** over feature completeness. When in doubt, consult the principles outlined in [The Twelve Factor App](https://12factor.net/) for guidance on how to work with this code base.

Detailed domain logic, Python standards and CI/CD rules live in `.agents/rules/`. Before editing,
read the rule file for the files you are touching:

| Rule file | Read when editing |
|---|---|
| `.agents/rules/architecture.md` | `src/hip_cargo/**/*.py` |
| `.agents/rules/python-standards.md` | any `**/*.py` (new or existing) |
| `.agents/rules/testing-and-ci.md` | `tests/**/*.py` or `.github/workflows/*.yml` |

## LLM Wiki (canonical implementation reference)

Deep reference documentation lives in `docs/wiki/` (start at
`docs/wiki/index.md`). Each page's frontmatter carries a
`last_verified_commit` stamp — the commit its claims were last checked
against.

* **Read the relevant wiki page before working in a subsystem** (container
  execution, remote URIs).
* **Update-as-you-touch rule:** if a change you make invalidates or extends a
  wiki page, update that page and refresh its `last_verified_commit`
  (`git rev-parse --short HEAD`) and `timestamp` in the same session, and add
  a line to `docs/wiki/log.md`.
* Specs and plans (e.g. under `docs/superpowers/`) are ephemeral process
  artifacts: fine to write during development, but they must **not** be
  retained as documentation — fold durable facts into the wiki and delete
  them before the work is merged.

## Core Dependencies

* Minimize external dependencies.
* Current allowed dependencies: `typer`, `pyyaml`, `libcst`, `ruff`, `fsspec`, `universal-pathlib`, `packaging`.
* **Note on packaging:** the wrapper's extras pre-flight evaluates requirement markers and specifiers from package metadata with it.
* **Note on hip-cargo-plugins:** a build requirement and dev dependency, never imported by hip-cargo or its tests. Its `image-version` build hook writes the image version file.
* **Note on Ruff:** `ruff` is a core dependency (not just dev) because `generate-function` runs `ruff format` and `ruff check --fix` on generated code.

## Container Image Tag

**Never change the container image tag** (`CONTAINER_IMAGE` in
`src/hip_cargo/_container_image.py`, or the `image:` line in `cabs/*.yml`),
and never edit or commit the image version file (`cabs/image-version.yml`),
which hip-cargo-plugins writes — see `.agents/rules/architecture.md` §4.

## Mandatory Development Workflow

**Always run linting after adding or modifying any code:**

```bash
uv run ruff format . && uv run ruff check . --fix
```

## Project Structure

```
hip-cargo/
├── src/hip_cargo/
│   ├── __init__.py           # Exports decorators, list types, and parsers
│   ├── _container_image.py   # Container image URL + optional GPU/RUN_ARGS_* (single source of truth)
│   ├── cabs/                 # Generated cab definitions (YAML)
│   │   ├── __init__.py
│   │   ├── image-version.yml # Written by hip-cargo-plugins; git ignores it
│   │   ├── generate_cabs.yml
│   │   ├── generate_function.yml
│   │   ├── generate_schemas.yml
│   │   └── init.yml
│   ├── cli/                  # Lightweight CLI wrappers
│   │   ├── __init__.py       # Main Typer app, registers commands
│   │   ├── generate_cabs.py
│   │   ├── generate_function.py
│   │   ├── generate_schemas.py
│   │   └── init.py           # hip-cargo init command
│   ├── core/                 # Core implementations (lazy-loaded)
│   │   ├── __init__.py
│   │   ├── generate_cabs.py
│   │   ├── generate_function.py
│   │   ├── generate_schemas.py # Pydantic schemas for tunable params
│   │   └── init.py           # Project scaffolding logic
│   ├── recipes/              # Stimela recipes for running via stimela
│   │   ├── __init__.py
│   │   └── gen_cabs.yml
│   ├── templates/            # Template files for hip-cargo init
│   │   ├── __init__.py
│   │   ├── cli_multi.py      # Multi-command CLI template
│   │   ├── cli_single.py     # Single-command CLI template
│   │   ├── Dockerfile
│   │   ├── onboard_cli.py    # Onboard command CLI template
│   │   ├── onboard_core.py   # Onboard command core template
│   │   ├── pyproject.toml
│   │   ├── tbump.toml
│   │   ├── licenses/         # MIT, Apache-2.0, BSD-3-Clause
│   │   └── workflows/        # GitHub Actions workflow templates
│   └── utils/                # Shared utilities
│       ├── __init__.py
│       ├── cab_to_function.py   # Generate function from cab YAML
│       ├── config.py            # Container image URL + GPU/RUN_ARGS readers from _container_image.py
│       ├── decorators.py        # @stimela_cab, @stimela_output
│       ├── extras.py            # Extras pre-flight: is pkg[extra] installed? (metadata only)
│       ├── introspector.py      # Extract metadata from functions
│       ├── metadata.py          # StimelaMeta
│       ├── runner.py            # Container fallback execution
│       ├── spec.py              # Shared IR (ParamSpec, CommandSpec, ModuleSpec)
│       ├── yaml_comments.py     # YAML comment extraction/preservation
│       └── types.py             # File/Directory/MS/URI + ListInt/ListFloat/ListStr NewTypes, parsers
├── tests/
│   └── fixtures/             # Fixture package for introspection tests
└── pyproject.toml
```

## Agent skills

### Issue tracker

Issues live in GitHub Issues on landmanbester/hip-cargo (via `gh`). See `docs/agents/issue-tracker.md`.

### Triage labels

Default vocabulary: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` + `docs/adr/` at the repo root (created lazily). See `docs/agents/domain.md`.
