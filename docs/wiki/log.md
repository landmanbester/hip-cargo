---
type: log
title: Wiki changelog
description: Chronological record of wiki updates.
timestamp: 2026-12-18
last_verified_commit: 9d4d63e
---

# Wiki changelog

## 2026-12-18 — `container-execution.md`: when a stale file is put right (verified at `d0d0c46`)

- A merge, pull or rebase rewrites a stale image version file only when it
  changes something; one that changes nothing fires no hook.

## 2026-12-18 — `container-execution.md`: the plugin tracks its main branch (verified at `672699a`)

- While it is private, hip-cargo-plugins is installed from its main branch in
  hip-cargo and the template, rather than pinned to a commit. `uv.lock` records
  the dev group's commit; the build requirements are not locked.

## 2026-12-14 — `container-execution.md`: the wrapper's missing-image error (verified at `a5830be`)

- A generated wrapper whose command's package isn't installed raises
  `RuntimeError` saying so, in place of the old "No Container URL" text.
- The migration section says to regenerate the CLIs, since every generated
  wrapper changes.

## 2026-12-14 — `container-execution.md`: the image version file (verified at `d53e318`)

- The cabs take their image from the image version file through the include
  form, and the container fallback reads the same file. The page documents
  the file's contract, the reader (with the legacy `CONTAINER_IMAGE` read for
  released packages), the stale-file gaps and their fixes, a missing image,
  and the migration to 0.6.0. `utils/config.py` owns the file's place and key,
  and a file without them raises `ValueError`.
- `GPU` and `RUN_ARGS_*` move to `_fallback_container.py`.
- `update-cabs`, its App and tbump's image steps are gone; CI's Code Quality
  job checks the cabs match the CLI instead.
- A section selector leaves `vars` behind, so the aggregate `cabs.yml`
  includes the image version file itself.
- `cli-dialect.md`: the scaffolded round-trip test no longer reads an image.
  `index.md`: the page's summary and the release-mechanics pointer.

## 2026-12-10 — `container-execution.md`: derived tags (verified at `47069fc`)

- hip-cargo and the template build with hip-cargo-plugins' `image-version`
  hook, pinned by git URL while the plugin is private. It writes the
  git-ignored image version file at install and from git hooks; the
  Dockerfile's install stage skips it. Nothing reads it yet.
- `publish-container.yml` builds each commit's image under its derived tag,
  once, with one concurrency group per commit; moves `:latest` only to main's
  tip; adds `:X.Y.Z` and `:X.Y` at a release; and builds any commit on
  request. The hand-set branch tag and its pre-commit gotcha are gone.
- tbump's and `update-cabs`' cab staging quote their glob, so `git add` skips
  the ignored file.
- hip-cargo's own workflows give git a read-only token for the private plugin.

## 2026-12-10 — `container-execution.md`: hatchling build backend (verified at `32b9eac`)

- hip-cargo and the template build with hatchling 1.27 or later (the first to
  write the PEP 639 license fields), uncapped, so a uv bump no longer has a
  `uv_build` cap to raise.
- Both sdists are restricted to `src/` plus the files hatchling always adds,
  so they hold what `uv_build`'s did, plus `.gitignore`.

## 2026-12-10 — `container-execution.md`: Python 3.11 floor (verified at `05d2d79`)

- hip-cargo and the template require Python 3.11 or later, so the extras
  pre-flight's example of an extra with no requirement for this environment
  is now a platform marker rather than Python 3.10 under #142's markers.

## 2026-12-01 — `container-execution.md`: changelog issue references (verified at `7941369`)

- `cliff.toml` (hip-cargo and the template) no longer strips every trailing
  `(#N)` with a preprocessor; the body template drops it only when it is the
  commit's own PR, so merge-commit repos and offline runs keep issue
  references (#146).

## 2026-12-01 — `container-execution.md`: Dependabot security-only (verified at `ddf7f39`)

- Every Dependabot ecosystem (hip-cargo and the template) has
  `open-pull-requests-limit: 0`, so the uv stage in both Dockerfiles is bumped
  by hand; the drift test keeps them equal.
- The ruff pre-commit hooks are local `uv run --no-sync ruff` hooks, so there
  is no ruff-pre-commit `rev` to keep in step with `uv.lock` (#119).
- Dropped the `docker` entry: Dependabot has no Docker security updates, so at
  limit 0 it did nothing.

## 2026-11-30 — `container-execution.md`: extras pre-flight (verified at `66d7a56`)

- The wrapper's guard now calls `preflight(func, params)` before the core
  import. It checks the `full` extra, and any extra a parameter declares with
  `requires_extra`, from package metadata (#132). A lazy import of a declared
  dependency no longer crashes mid-run instead of falling back.
- A string default is converted as Typer converts it before the
  comparison, so `"./model.zarr/"` still counts as the default.
- An extra with requirements but none for this environment (Python 3.10
  under #142's markers) is reported as unsupported, with no `name`.
- A version the specifier excludes only warns; a missing requirement still
  blocks, with a short message.

## 2026-11-19 — `container-execution.md`: import-time fallback checks (verified at `a608aac`)

- An `ImportError` meant to request the container must be raised while
  `core/<name>` is imported; one raised in the core call propagates.
- The wrapper re-imports `typer` only when the name is shadowed.
- The `:X.Y.Z` image is published even when the release tests fail.

## 2026-11-19 — `container-execution.md`: typer-named parameters (verified at `636fdc5`)

- The fallback message imports `typer` locally, so a parameter or command
  named `typer` no longer turns the fallback into an `AttributeError`.

## 2026-11-19 — `container-execution.md`: release tests, fallback reason (verified at `1f7327c`)

- `publish.yml` runs the test suite before PyPI, since CI never sees the
  tbump release commit.
- The generated wrapper prints the caught `ImportError` before falling back.

## 2026-11-19 — `container-execution.md`: fallback scope, CI triggers, hooks (verified at `70b29f0`)

- The generated wrapper re-raises an `ImportError` named in the command's own
  package instead of falling back; lazy `[full]` imports are #132.
- `ci.yml` runs on pull requests only, so the `update-cabs` bot commit is
  never tested and `[skip checks]` only stops that workflow re-triggering.
- Hooks and tbump run `uv run --no-sync hip-cargo`; any `git+` line in the
  lock export needs `git` in the image; noted the PyPI/image release race.

## 2026-11-19 — `container-execution.md`: Dependabot-visible uv stage (verified at `6aa584a`)

- uv enters the image from a named `FROM ... AS uv` stage (bumped to 0.13.9)
  so the new `docker` Dependabot entry can update it; `python` minor/major
  updates are ignored. `uv_build` cap raised to `<0.14.0`.
- Repaired the multi-arch paragraph, which the previous entry had split.

## 2026-11-18 — `container-execution.md`: image labels on multi-arch builds (verified at `04c5e48`)

- `publish-container.yml` gained a `meta` job; per-arch builds set the OCI
  labels again (lost in the #121 split) and the merge job adds index
  annotations.
- The `Dockerfile` (own and template) installs from `uv.lock` with
  `uv export --locked`, so both architectures get the same versions.

## 2026-11-17 — `remote-uris.md`: remote support stops at the wrapper (verified at `aeaaa4a`)

- Added the #96 caveat: hip-cargo makes the CLI accept remote URIs; whether a
  command works on one depends on its `core/`, which may be local-only in both
  execution modes.

## 2026-11-17 — `cli-dialect.md`: two-way round-trip template (verified at `359c0ac`)

- The scaffolded `tests/test_roundtrip.py` now checks both directions against
  the committed `cli/` and `cabs/`, discovers commands, and needs no install
  (#115).

## 2026-11-17 — `cab-yaml-emission.md`: value-checked info rewrite (verified at `dbbf133`)

- Replaced "What the guard does not catch" with how #116 closes it:
  `format_info_fields` decodes each scalar with YAML and keeps only a rendering
  that reloads to the same value; `allow_unicode=True` on the dump; non-literal
  numeric defaults raise.
- Recorded the gotcha that a parameter's inline comment is only read when
  `help=` is the last `typer.Option` argument with no trailing comma.

## 2026-11-17 — `remote-uris.md`: shared path NewTypes (verified at `6e40c1d`)

- `File`/`Directory`/`MS`/`URI` now live in `utils/types.py` and are exported
  from `hip_cargo`; generated modules import them instead of declaring
  `NewType(..., Path)` locally (#114).

## 2026-11-17 — `container-execution.md`, `remote-uris.md`: fallback scope and one `params` dict (verified at `24e1fa7`)

- Generated wrappers now guard only the core import and the remote pre-flight
  with `except ImportError`; the core call runs in `else:` so run-time
  `ImportError`s propagate (#120). One `params` dict feeds the pre-flight, the
  core call (`**params`) and `run_in_container` (#118), which also fixes the
  resolved container `image` shadowing a parameter named `image`.
- `preflight_remote_must_exist` now imports the fsspec backend for every remote
  protocol in use, so a missing `[s3]`/`[gcs]`/`[azure]` extra still falls back
  before any work starts.

## 2026-11-17 — `container-execution.md`: the load-bearing generated import (verified at `fbfc9c7`)

- Recorded why `generate_function` emits a `get_container_image` import that
  ruff then removes: it decides the wrapping of the `from hip_cargo import`
  line. #121 removed it as dead code, which broke the round-trip of six
  downstream CLIs (pfb-imaging x5, meerkat-beams `bds_to_xradio`); restored.

## 2026-11-17 — `container-execution.md`: maintainer-owned image tag (verified at `a470098`)

- `publish-container.yml` (and its `hip-cargo init` template) no longer builds
  on PR pushes: images come from pushes to main, `v*` tags, and manual
  `workflow_dispatch` runs on feature branches (`feat/x` → `:feat-x`).
- The tag lifecycle now states that agents never change the tag; feature-branch
  tags are an optional, maintainer-only step. Matches pfb-model-spec,
  pfb-imaging and meerkat-beams.
- Test list: `test_container_resolution.py` (a copy of `test_config.py`'s
  `TestGetContainerImage`) was deleted; point at `test_config.py`.
- `publish-container.yml` gained a per-ref `concurrency` group so the
  `update-cabs` bot push cancels the superseded merge build.
- Images are now multi-arch (native amd64 + arm64 builds, merged by digest),
  matching pfb-imaging; CI tests the oldest and newest Python plus one arm64
  job.

## 2026-09-23 — `cab-yaml-emission.md` records what the guard misses (verified at `960f3e1`)

- Added the failure table for the cases that survive the `yaml.safe_load`
  guard: a trailing colon, `" #"`, a leading `"- "` and non-ASCII. Two of them
  are silent, because the guard checks that the output parses rather than that
  it round-trips by value.
- Noted that `get_cst_value`'s fallback still emits source text as a value for
  anything it cannot evaluate; #109 fixed one instance, not the class.
- Tracked in #116.

## 2026-09-19 — `cli-dialect.md` added (verified at `4532253`)

- New page recording the closed set of typer constructs a CLI module may use,
  and why: the cab and the module are two renderings of one definition, so the
  writable language is whatever a cab can express.
- Prompted by #112 and #113 — `typer.Option` param_decls were mis-parsed into
  `default`, and `typer.Argument` failed either as a round-trip line diff or as
  an internal `RuntimeError`. Both are now rejected at parse time with a message
  naming the rule.
- `index.md` re-stamped; it was last touched by `5d56942` without one.

## 2026-09-18 — cab YAML emission documented (verified at `5d56942`)

- **Added** `cab-yaml-emission.md`: how CLI source becomes cab YAML, why
  `get_cst_value`'s source-text fallback is a silent-corruption risk (signed
  literals), the three invariants `format_info_fields` must preserve, and the
  new `yaml.safe_load` guard in `generate_cabs`. Written alongside the fixes
  for #109 and #110.

## 2026-09-18 — monitoring and transpile removed (verified at `7e1a122`)

- Deleted `progress-protocol.md`, `diagnostics.md`, `monitoring-api.md`,
  `optimising-pipelines.md`, and `transpile.md`: the monitoring stack
  (progress protocol, Ray aggregator, FastAPI server, per-task diagnostics)
  and `hip-cargo transpile` were removed from hip-cargo. Run state, logs and
  dashboards are left to Ray/Prefect; any web UI belongs downstream.
  Everything is preserved on the `wilful` branch.

## 2026-09-18 — writable inputs mounted rw (verified at `7dae314`)

- `container-execution.md`: mount resolution honours `writable: true` on
  inputs (#98), so a cab that updates an MS in place gets an rw bind mount.

## 2026-07-24 — post-ultra-review release-blocker fixes (verified at `50f3eea`)

- `transpile.md`: four new refusals in the grammar table (`unsafe-name`,
  `name-collision`, `reserved-name`, `unsupported-default`) from codegen
  injection hardening; new "Failure semantics" section (the `_check` probe,
  `STEP_FAILED`/`FAILED`, non-zero exit).
- `monitoring-api.md`: monitoring extra is now Python 3.11+; `/api/pipelines/submit`
  returns 501 (shell-injection placeholder removed); "Known limitations"
  section for the three monitoring majors deferred to the Ray-native thinning.
- `README.md`: monitoring extra is a Python 3.11+ feature; lightweight 3.10
  installs route heavy work through the containerised backend.
- Salvaged the adversarial wheel-review (`docs/review-artifacts/wheel-review.md`)
  — the Ray-native deletion map the thinning epic works from.

## 2026-07-13 — transpile v1 (verified at `ebbd1fb`)

- New page `transpile.md`: `hip-cargo transpile` v1 — restricted-grammar
  validation with named refusals, data-edge inference, static `_inmem`
  detection (LibCST, no imports), tasks/runner/cli codegen.
- Index updated. Deferred items (per-step resources, `image_uri`,
  loops/nesting, packaging) tracked on the page.
- Live proof landed on stokify branch `transpile` (commit `a761616`):
  committed `src/stokify/transpiled/`, `stokify transpiled run`,
  `demo.py --transpiled` (RESULT: PASS), structural + e2e tests.
- Ephemeral transpile spec/plan folded here and deleted (per CLAUDE.md rule).

## 2026-07-13 — bundle created (verified at `a1b714a`)

- Initial pages: `progress-protocol.md`, `diagnostics.md`,
  `monitoring-api.md`, `optimising-pipelines.md`, `container-execution.md`,
  `remote-uris.md`.
- Folded the durable content of, and retired, `docs/superpowers/specs/*`,
  `docs/superpowers/plans/*`, and `docs/rfc-revision-and-stokify-task.md`
  (point-in-time process artifacts; recoverable from git history — last
  present at commit `a1b714a`).
- Context: per-task diagnostics (DIAGNOSTIC event, report join,
  `/api/progress/{id}/diagnostics`) landed on `apis` between `1eeaa4f` and
  `a1b714a`; the pynvml GPU tier from the original design is deferred.
