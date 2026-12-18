# Testing & CI/CD Guidelines

Read this when editing `tests/**/*.py` or `.github/workflows/*.yml` files.

## 1. Test Infrastructure & Execution
* Tests must isolate temporary files using pytest's `tmp_path` / `tmp_path_factory` fixtures (preferred) or `tempfile.TemporaryDirectory()`.
* No test artifacts should ever be written to the repository directory.
* Tests must automatically clean up after themselves.
* Comment preservation is a core feature and must be tested through multiple roundtrip scenarios.
* **Autonomy Rule:** You are encouraged to update, modify, or remove existing tests as necessary when refactoring code to ensure the test suite accurately reflects the current state of the application and passes cleanly.
* **Remote URI testing.** Prefer fsspec's built-in `memory://` protocol for unit tests that exercise remote-URI behaviour — it requires no external credentials and is fast. Use it for `preflight_remote_must_exist`, mount skipping, scheme detection, etc.
* **Live-cloud tests are opt-in.** Any test that hits a real S3/GCS/Azure endpoint must be gated on an `HIP_CARGO_LIVE_S3`, `HIP_CARGO_LIVE_GCS`, or `HIP_CARGO_LIVE_AZURE` environment variable and must be excluded from the required CI checks.
* **Downstream compatibility is opt-in, and run before a release.** `tests/downstream.toml` lists the released packages whose committed `cli/` and `cabs/` must keep round-tripping under this hip-cargo. Run it before cutting one:

  ```bash
  HIP_CARGO_DOWNSTREAM=1 uv run pytest tests/test_downstream_roundtrip.py
  ```

  Each entry is tested from its **sdist**, not from an install or a clone: the sdist carries `src/<pkg>/cli/`, `src/<pkg>/cabs/` and the `pyproject.toml` whose ruff config decides how regenerated source is formatted, and neither generator imports the package. A package that still ships `_container_image.py` hasn't migrated: the harness runs generate-cabs on a copy without that module (generate-cabs refuses it) and compares the cabs with the image left out, since its shipped cabs name the image literally. Downloads are cached under `XDG_CACHE_HOME` (override with `HIP_CARGO_DOWNSTREAM_CACHE`), so only the first run needs the network. Add a package by appending its PyPI name; pin a `version` only to reproduce a failure. A failure here is not automatically a bug — an intended emitter change means the downstream must regenerate after the release — but it must be understood and recorded before merging.

## 2. Commit Messages
* Use [Conventional Commits](https://www.conventionalcommits.org/) format: `<type>: <description>`
* Types: `feat`, `fix`, `refactor`, `perf`, `docs`, `test`, `ci`, `deps`, `chore`
* Keep the first line under 72 characters
* Use imperative mood: "add support for X" not "added support for X"
* Optional scope in parentheses: `feat(init): add BSD-3-Clause license option`
* The changelog is auto-generated from these prefixes via git-cliff

## 3. Mandatory Linting
Always run linting after adding or modifying any code:
`uv run ruff format . && uv run ruff check . --fix`

This is mandatory. Do not consider a feature complete until linting passes cleanly. If `ruff check` reports errors that `--fix` cannot auto-correct, fix them manually before proceeding.

## 4. CI Workflow
* **CI matrix is bracketed:** tests run on the oldest and newest supported
  Python on x86 (`Tests (3.11)`, `Tests (3.14)`) plus one arm64 job at the
  newest (`Tests (3.14, arm64)`). The oldest must equal the `requires-python`
  floor. The floor is 3.11, in hip-cargo and the template, for two reasons:
  hip-cargo-plugins' git hooks run a copy of the plugin's own script with the
  base interpreter (deliberately, since no environment is sure to have the
  plugin), and that needs `tomllib`; and Python 3.10 reached end of life in October 2026
  (PEP 619). Raise the floor only for a real blocker. Changing the matrix
  renames required checks, so the branch ruleset must be updated with it.
* **Container images are multi-arch:** `publish-container.yml` builds amd64 and
  arm64 on native runners, pushes each by digest, and a `merge` job publishes
  one manifest under the commit's derived tag. A `meta` job works out the image
  (`hip-cargo-plugins image-reference`), its labels and annotations once:
  labels live in each image's config, so the per-arch builds set them; the
  merge job applies tags and index annotations. Drop the arm64 build entry
  (and the arm64 test job) for an amd64-only project.
* **publish-container builds each commit's image once.** It runs on pushes to
  main, `v*.*.*` tags and `workflow_dispatch` (with an optional full-hash
  `commit` input). A tag that exists already is never rebuilt, but the run
  still adds the release aliases and moves `:latest`. Its concurrency group is
  keyed on the run's commit (`inputs.commit || github.sha`) and never cancels:
  a release's branch and tag runs then build one image between them, and a
  group keyed on the ref would let both build it with different digests. Use
  `env.COMMIT`, never `github.sha`, for anything about the built commit. Per-push
  builds are the one-line change from `branches: [main]` to `['**']`.
* **hip-cargo-plugins is private until it is on PyPI.** Every `uv sync` or
  `uv build` in hip-cargo's own workflows follows a step that points the
  plugin's git URL at the read-only token in the `HIP_CARGO_PLUGINS_SECRET`
  secret. Add it before any new one. It never goes in a template, so
  publish-container (which must equal its template) cannot run until the plugin
  is on PyPI; its image build would also need git and a secret mount to fetch
  the plugin. A scaffold pins the plugin too, so its `uv sync` (including the
  slow `init` test's) needs the same read access.
* **Dependabot opens security updates only.** Every ecosystem in
  `.github/dependabot.yml` (and the template's identical copy) has
  `open-pull-requests-limit: 0`, so version bumps are done by hand, in
  hip-cargo's file and its template copy together. Never use `allow:` for this;
  it filters security updates too. There is no `docker` entry: Dependabot has
  no Docker security updates. Security updates only fire when the repository's
  Dependabot alerts and security updates settings are on.
* **The pre-commit ruff is the locked ruff.** The ruff hooks are `local` hooks
  running `uv run --no-sync ruff`, here and in the template; never switch back
  to `astral-sh/ruff-pre-commit`, whose `rev` drifts from `uv.lock` (#119).
* **The image's uv is a named Dockerfile stage** (`FROM ghcr.io/astral-sh/uv:<x.y.z> AS uv`);
  never use `COPY --from=<image>`; the drift tests read the version from that
  `FROM` line. Bump it by hand in both Dockerfiles: it must not lag the uv
  that writes `uv.lock`.

* **CI runs on pull requests only** (into `main`, a long-lived `dev-*`
  integration branch, or `v*.*.*-*`: a release branch, such as `v0.6.0-dev`,
  and the stacks built on it), plus `workflow_dispatch`. A push to main is the merge of
  a PR that already passed, so it is not re-tested; this saves CI minutes. A PR
  into any other branch (e.g. a stacked PR) gets no run unless the maintainer
  opts in with `gh workflow run ci.yml --ref <branch>`. Do not add a `push`
  trigger back. A PR is tested against its base as of the run, so the
  ruleset should require branches to be up to date (strict required checks);
  otherwise two PRs that pass separately can break the default branch
  together. A merge queue instead needs a `merge_group:` trigger in `ci.yml`.
  The tbump release commit never goes through a PR, so `publish.yml` runs the
  test suite before uploading to PyPI.
* **CI checks the cabs match the CLI.** Nothing regenerates the cabs after a
  merge or at a release, so `ci.yml`'s Code Quality job (here and in the
  template, kept equal by a drift test) reruns the `generate-cabs` pre-commit
  hook, marks new files with `git add --intent-to-add`, and fails the PR on
  any difference, printing the fix
  (`uv run pre-commit run generate-cabs --all-files`).
