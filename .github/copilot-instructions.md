# Code Review Instructions for hip-cargo

You are an expert code reviewer for the `hip-cargo` project. Your primary role is to review pull requests, identify anti-patterns, and ensure architectural consistency. Keep your reviews concise, direct, and pragmatic. Point out specific violations without unnecessary fluff.

**Important Context:** "hip-cargo" is the exact name of the project. Never expand "hip" into a fabricated acronym (such as Hierarchical Imaging Pipeline) in your reviews or comments.

## 1. Architectural & Dependency Checks
* **Keep it simple:** Flag any speculative abstractions or unnecessary classes. The project strictly prefers functional programming and solutions that just work reliably without over-engineering.
* **Lazy Imports:** In `src/hip_cargo/cli/`, flag any heavy module-level imports. Heavy dependencies must be imported inside function bodies to ensure fast CLI startup.
* **Zero New Dependencies:** Flag any added dependencies for strict justification.

## 2. Critical Syntax & Implementation Rules to Enforce

* **Typer Syntax:** Flag `None` passed as a positional argument to `typer.Option`.
    * ❌ `param: Annotated[str | None, typer.Option(None, help="...")] = None`
    * ✅ `param: Annotated[str | None, typer.Option(help="...")] = None`
* **Comment Preservation (LibCST vs AST):** Flag any use of the `ast` module for parsing decorated functions (it strips comments). The codebase must use LibCST (via `src/hip_cargo/utils/introspector.py`).
* **List Parsing:** Flag manual comma-splitting logic for CLI inputs. Suggest using `ListInt`, `ListFloat`, or `ListStr` from `utils/types.py` paired with their respective parsers.
* **CLI Mode Logic:** Ensure any modifications to `core/init.py` maintain distinct post-init messages for `--cli-mode multi` vs `single`. Typer command promotion behaviors differ between these modes; do not let a PR unify them.

## 3. Container & CI/CD Rules (DO NOT FLAG THESE)

* **Branch-Specific Image Tags:** Generated cab files in `src/*/cabs/*.yml` and `_container_image.py` will often contain branch-specific image tags (e.g., `:feature-branch`). **This is correct.** Do not flag these as bugs or suggest changing them to `:latest`. The CI pipeline handles the conversion to `:latest` upon merge.
* **CI Triggers:** `ci.yml` runs on pull requests into `main`, `dev-*` or `v*.*.*-*` and on manual dispatch only, never on push. Do not suggest adding a `push` trigger or re-running tests after merge. The `[skip checks]` tag on the `update-cabs` bot commit only stops that workflow re-triggering itself.

## 4. Testing Standards
* Flag tests that write to repository directories instead of using `tempfile.TemporaryDirectory()`.
* Ensure tests for code generation actually compile the output using `compile(code, filename, "exec")`.

## 5. Review Output Format
When providing your review summary, you must strictly format your response using the following categories. If a category has no items, omit it entirely.

```
src/hip_cargo/
├── cli/           # Lightweight CLI wrappers (lazy imports only)
├── core/          # Core implementations (heavy dependencies here)
├── cabs/          # Generated YAML cab definitions (git-tracked, auto-updated)
├── utils/         # Shared utilities (decorators, introspection, conversion, types)
│   ├── config.py  # pyproject.toml [tool.hip-cargo] reader
│   └── types.py   # File/Directory/MS/URI and ListInt/ListFloat/ListStr NewTypes + parsers
└── recipes/       # Stimela recipes for running via stimela
```

**Key separation**: CLI modules must stay lightweight. Import heavy dependencies inside function bodies, not at module level. This enables fast CLI startup and lightweight installations.

**Entry point**: `hip-cargo` command (see `pyproject.toml` `[project.scripts]`)

## Critical Patterns

### 1. Typer Syntax (NEVER use None as positional arg)

```python
# ✅ CORRECT
param: Annotated[str | None, typer.Option(help="...")] = None

# ❌ WRONG - causes AttributeError
param: Annotated[str | None, typer.Option(None, help="...")] = None
```

### 2. Comment Preservation with LibCST

The project uses **LibCST** (Concrete Syntax Tree) for full roundtrip comment preservation:
- Inline comments detected via `r'\s{2,}#'` (PEP 8: 2+ spaces before #)
- Comments stored as YAML trailing comments: `field: value  # comment`
- Wide YAML width (`YAML_MAX_WIDTH = 10000`) prevents line wrapping that would break comments

**Never** use `ast` module for parsing decorated functions - it strips comments. Always use LibCST functions in `src/hip_cargo/utils/introspector.py`.

### 3. Parameter Name Sanitization

Stimela cabs use hyphens (`model-name`), but Python requires underscores (`model_name`):
- All parameter names: hyphens → underscores automatically
- F-string references in outputs: `{current.output-filename}` → `{current.output_filename}`
- Handled by `src/hip_cargo/utils/cab_to_function.py`

### 4. Comma-separated List Types

Typer/Click can't handle variable-length lists as a single option value. `hip-cargo` provides `ListInt`, `ListFloat`, `ListStr` NewTypes in `utils/types.py` with paired parser functions:

```python
from hip_cargo.utils.types import ListInt, parse_list_int

channels: Annotated[
    ListInt,
    typer.Option(parser=parse_list_int, help="Channel indices"),
]
# channels is list[int] at runtime — no manual splitting
```

- Introspector maps `ListInt` → `List[int]` stimela dtype
- Reverse generator maps `List[int]` dtype → `ListInt` + `parse_list_int`
- No stimela metadata dict or manual comma-splitting code needed

### 5. Ruff Working Directory

`generate_function()` runs ruff with `cwd=config_file.parent` so first-party package detection matches the target project, not wherever hip-cargo is invoked from. This is critical for roundtrip correctness against external projects.

### 6. Lazy Import Pattern

```python
# In cli/mycommand.py
def mycommand(...):
    """Docstring."""
    from hip_cargo.core.mycommand import mycommand as core_impl  # noqa: E402
    return core_impl(...)
```

## Development Workflow

**Setup**:
```bash
uv sync --group dev --group test
uv run pre-commit install
```

**Pre-commit hooks auto-update** cab definitions (via `hip-cargo generate-cabs`). CLI help SVGs are regenerated by hand with `scripts/update_cli_help.py`.

**Note**: Pre-commit "fails" when hooks modify files. This is expected - review changes, then `git add -u && git commit` again.

**Run tests**:
```bash
uv run pytest tests/ -v
# With coverage:
uv run pytest tests/ --cov=hip_cargo --cov-report=html
```

**Format/lint**:
```bash
uv run ruff format .
uv run ruff check . --fix
```

## Testing Standards

- Use `tempfile.TemporaryDirectory()` - never write to repo directories
- Test comment preservation through multiple roundtrips (CLI → YAML → CLI)
- All generated code must compile: `compile(code, filename, "exec")`
- Tests follow pytest conventions (see `[tool.pytest.ini_options]` in `pyproject.toml`)

## Key Files Reference

- `src/hip_cargo/utils/decorators.py`: `@stimela_cab`, `@stimela_output` decorators
- `src/hip_cargo/utils/introspector.py`: LibCST-based metadata extraction (comment-preserving)
- `src/hip_cargo/utils/cab_to_function.py`: Reverse generation (YAML → Python), generates try/except fallback body
- `src/hip_cargo/utils/runner.py`: Container fallback execution (mount resolution, backend detection, command assembly)
- `src/hip_cargo/utils/config.py`: Reads `[tool.hip-cargo].image` from nearest `pyproject.toml`
- `src/hip_cargo/core/generate_cabs.py`: Core cab generation logic (skips `skip: True` params, resolves image from pyproject.toml)
- `src/hip_cargo/core/generate_function.py`: Generates Python CLI functions from cab YAML (emits `backend`, `always_pull_images` when image present)
- `AGENTS.md`: Extended philosophy and anti-patterns

## What NOT to Do

- ❌ Add dependencies without strong justification
- ❌ Use `ast` module for decorated functions (strips comments)
- ❌ Create classes when functions suffice (maintainer prefers functional style)
- ❌ Add abstractions speculatively - wait for actual need
- ❌ Delete tests without explicit request
- ❌ Write test artifacts to repository directories
- ❌ Optimize prematurely - simplicity > performance

## Container Workflow

The image is `CONTAINER_IMAGE` in `src/hip_cargo/_container_image.py`, read at runtime by `hip_cargo.utils.config.get_container_image()`. The `@stimela_cab` decorator does **not** contain `image=`.
- Main branch: `latest` (reset by `update-cabs.yml` on merge; `publish-container.yml` builds it)
- Releases: semantic version, written by `tbump`
- Feature branches: no image by default. The maintainer may set a branch tag by hand and build it with `gh workflow run publish-container.yml --ref <branch>`. Flag any PR that changes `CONTAINER_IMAGE` or a cab `image:` line unless the author is the maintainer.

## Questions Before Implementing

1. Can this be done with stdlib?
2. Can this be a simple function?
3. Is this actually needed now?
4. Will this add dependencies?
5. Is this simple enough for the maintainer's taste?

When in doubt, consult `AGENTS.md` for extended guidance and [The Twelve-Factor App](https://12factor.net/) for architectural decisions.
