# AGENTS.md — Project Context

This project was bootstrapped with [`hip-cargo init`](https://github.com/landmanbester/hip-cargo).
It is a **hip-cargo package**: a Python CLI whose commands are decorated so that
Stimela cab definitions are generated automatically from the CLI source. Cabs
let the same commands be invoked from Stimela recipes and from `<CLI_COMMAND>`
on the command line interchangeably.

When working in this repo, treat the patterns in the rules below as load-bearing
— they are what makes the round-trip between CLI source, generated cabs, and
container fallback work. If you find yourself wanting to deviate, stop and check
[hip-cargo's own docs](https://github.com/landmanbester/hip-cargo) first.

Read the relevant file in `.agents/rules/` before editing.

| Rule file | Read it when editing |
|---|---|
| `.agents/rules/architecture.md` | `src/<PACKAGE_NAME>/**` — package layout, install modes, container fallback, cab generation. |
| `.agents/rules/python-standards.md` | any `**/*.py` — type hints, lazy imports, Typer syntax, hip-cargo types. |
| `.agents/rules/testing-and-ci.md` | `tests/**` or `.github/workflows/**` — round-trip tests, dev workflow, commits. |

**Never change the container image tag** (`CONTAINER_IMAGE` in
`src/<PACKAGE_NAME>/_container_image.py`, or the `image:` line in `cabs/*.yml`).
The maintainer sets it by hand — see `.agents/rules/architecture.md`.

---

## Where to Go Deeper

- hip-cargo source & docs: <https://github.com/landmanbester/hip-cargo>
- Stimela: <https://github.com/caracal-pipeline/stimela>
- Twelve-factor principles guide most architectural decisions in this repo:
  <https://12factor.net/>
