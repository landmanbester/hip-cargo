# Changelog

All notable changes to hip-cargo are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.5.0] - 2026-12-02

### CI

- Drop the no-op docker Dependabot entry and stale comments
- Limit Dependabot to security updates, run the locked ruff in pre-commit

### Dependencies

- Bump the template Dockerfile's uv stage to 0.13.10
- Bump astral-sh/uv from 0.13.9 to 0.13.10 in the docker group

### Documentation

- **wiki**: Restamp container-execution at 7941369
- **wiki**: Restamp container-execution at ddf7f39
- **wiki**: Restamp container-execution at the Dependabot change

### Fixed

- **init**: Keep (#N) references in the changelog template

### Testing

- Render the changelog with each cliff.toml
- Annotate the pre-commit ruff drift test's return type


## [0.5.0rc2] - 2026-11-30

### Testing

- **init**: Resolve the scaffold's hip-cargo floor from this checkout


## [0.5.0rc1] - 2026-11-30

### Added

- **runner**: Fall back when an extra the run needs is missing
- **init**: Scaffold a two-way round-trip test that discovers commands

### CI

- Drop dead uv cache steps and tidy changelog entries
- Test the release commit before publishing to PyPI
- Run CI on pull requests only and drop the [skip checks] gate
- **init**: Test the lightweight install on Python 3.10 in the template
- Publish multi-arch images and bracket the CI Python matrix
- Cancel superseded container builds on the same ref
- Publish the container on main and on demand, not on every PR push

### Changed

- Remove dead code and the typing-extensions dependency

### Dependencies

- **docker**: Bump the image's uv to 0.13.9 and let Dependabot track it
- Bump packages with open security advisories

### Documentation

- Document installing next to stimela and cult-cargo with Pydantic 2
- **wiki**: Restamp container-execution at the extras changes
- Say why py.typed is there
- **wiki**: Record import-time fallback checks and the image race
- Raise fallback-requesting ImportErrors at core import time
- **wiki**: Note the local typer import in the fallback
- **wiki**: Record release testing and the fallback reason
- Require up-to-date branches and fix the onboard check names
- Note git sources in the image build and refresh the wiki
- **rules**: Scope the LibCST requirement to the generators
- **init**: Show the python_version marker for 3.11-only full deps
- Configure agent skills (issue tracker, triage labels, domain docs)

### Fixed

- **generate-function**: Accept a command named get_container_image
- **init**: Let test_extras accept a package's own aggregate extras
- **init**: Simulate os_name for each platform in test_extras
- **init**: Test only full on arm64 and keep every extra off 3.10
- **runner**: Refuse an extra with nothing for this Python, warn on versions
- **runner**: Convert a string default as Typer does before comparing
- **generate-function**: Alias helpers a command's name would hide
- **generate-function**: Reject a remote ruff config with a clear error
- **generate-function**: Keep symlinked ruff configs and catch OSError
- **generate-function**: Pass the ruff config as an absolute path
- **init**: Ignore bare annotations when finding the core function
- **init**: Skip aliased and conditional core functions in the contract check
- **init**: Fail the template contract check on a stale core import
- **init**: Run stage-less pre-commit hooks once per commit
- **generate-function**: Re-import typer only when the name is shadowed
- **generate-function**: Import typer locally for the fallback message
- **generate-function**: Print why --backend auto fell back to a container
- **generate-function**: Re-raise ImportErrors from the command's own package
- **docker**: Install container images from uv.lock
- **templates**: Make the round-trip test template ruff-clean as shipped
- **init**: Keep the pre-commit ruff equal to the locked ruff
- **templates**: Restore OCI labels on multi-arch container images
- **generate-cabs**: Handle embedded newlines and typer.Option(default=...)
- **generate-cabs**: Check that cab YAML loads back as the source value
- **generate-function**: Import UPath-backed path types from hip_cargo
- **generate-function**: Keep wrapper locals from shadowing the command
- **generate-function**: Guard only the core import in generated wrappers
- **generate-function**: Restore the import that decides import wrapping

### Miscellaneous

- Run the generate-cabs hooks through the locked hip-cargo

### Testing

- Pin the release test Python to the newest CI Python
- Skip the typer-named command case on Python 3.14
- **init**: Prove the template contract checks fail on broken contracts
- **init**: Check the core signature and CLI registration in scaffolds
- Fail when the template's uv or uv_build drifts from hip-cargo's
- Annotate the labels test's return type
- **init**: Fail on a committed cab whose CLI module was deleted
- Add return type hints to the roundtrip tests
- Prune redundant and vacuous tests


## [0.4.0] - 2026-09-23

### Added

- **BREAKING:** Remove monitoring stack and transpile

### CI

- **init**: Sync template workflow actions with hip-cargo's

### Dependencies

- Upgrade lockfile to clear open security alerts
- Update uv-build requirement ([#92](https://github.com/landmanbester/hip-cargo/pull/92))
- Bump the python-minor-patch group across 1 directory with 13 updates ([#89](https://github.com/landmanbester/hip-cargo/pull/89))

### Documentation

- **wiki**: Stamp cab-yaml-emission against its update
- **wiki**: Record what the cab YAML guard does not catch
- **test**: Say why the harness reads image back from the cabs
- **wiki**: Stamp cli-dialect against its fix commit
- **wiki**: Stamp cab-yaml-emission against its fix commit
- **wiki**: Refresh freshness stamps after removal
- Update changelog
- Update changelog
- **init**: Drop rules duplicated in the CLAUDE.md template

### Fixed

- **introspector**: Reject typer constructs a cab cannot express
- **cabs**: Stop emitting broken or mistyped cab YAML
- **init**: Keep the template hip-cargo floor PEP 508-valid
- **init**: Make pyproject template valid TOML and current
- Sprint 2026-09-18 — dependabot policy, init template, writable mounts, optional choices ([#101](https://github.com/landmanbester/hip-cargo/pull/101))

### Miscellaneous

- Bump pre-commit ruff to match locked ruff 0.16.8
- Exclude markdown from ruff format

### Testing

- Add an opt-in downstream round-trip harness
- **init**: Guard templates against drift from hip-cargo's config


## [0.3.0] - 2026-07-24

### Added

- Monitoring, per-task diagnostics, LLM wiki, and hip-cargo transpile v1 ([#84](https://github.com/landmanbester/hip-cargo/pull/84))

### CI

- Bump actions/cache from 5 to 6 in the github-actions group

### Changed

- Centralize list-default parsing in LIST_DTYPE_PARSERS

### Fixed

- Make sure list defaults are respected in both directions

### Miscellaneous

- Updated container tag


## [0.2.2] - 2026-06-24

### Added

- Add gpu args to _container_image.py to allow executing in containerised backend
- **runner**: Print full container command on fallback
- **init**: Scaffold commented GPU/RUN_ARGS in _container_image.py
- **runner**: Pass GPU and per-backend run-args into container cmd
- **runner**: Map resolved GPU spec to per-runtime flags
- **runner**: Resolve GPU request with env override and auto-detect
- **runner**: Read GPU/RUN_ARGS from package _container_image

### CI

- Bump actions/checkout from 6 to 7 in the github-actions group

### Changed

- **runner**: Tighten device-spec handling; doc podman caveat; strengthen tests

### Documentation

- Document GPU passthrough and RUN_ARGS in README and CLAUDE.md
- Document GPU passthrough and per-backend run-args
- Add GPU container-fallback implementation plan
- Add GPU container-fallback design spec

### Fixed

- **runner**: Normalise bare docker GPU index lists to device= form
- Address Copilot review on PR #80
- **runner**: Annotate _load_container_image_module return type

### Testing

- Add opt-in live GPU container smoke test
- **runner**: Cover /dev/nvidia0 detection and singularity auto-gating


## [0.2.1] - 2026-05-11

### Added

- **init**: Expand templates to give agents more context of the expected hip-cargo project structure after a fresh init
- Add schema generator
- **packaging**: Add s3/gcs/azure/all optional extras
- **runner**: Hint at hip-cargo[s3/gcs/azure] extras on missing runtime
- **runner**: Forward credential env/mounts to container cmd
- **runner**: Add per-scheme credential env/mount maps
- **codegen**: Emit parse_upath parser and must_exist pre-flight
- **runner**: Add preflight_remote_must_exist for remote URIs
- **runner**: Skip remote UPaths in mount resolution
- **runner**: Add remote-URI protocol detection helpers
- **runner**: Widen _is_path_type to cover UPath
- **types**: Back File/Directory/MS/URI with UPath
- **types**: Add parse_upath parser and re-export UPath

### Dependencies

- Add fsspec and universal_pathlib as core dependencies

### Documentation

- **readme**: Add Remote URIs and object stores section

### Fixed

- Replace incorrect <CLI_COMMAND> with hip-cargo in pre-commit template
- Make pyproject.toml PEP639 compliant
- Address copilot comments
- Mount implicit outputs, walk up ancestors when directory does not exist
- **review**: Respond to copilot comments

### Miscellaneous

- Change image tag to branch name
- Merge in main

### Other

- **docker**: Install hip-cargo[all] for remote URI support

### Testing

- **init**: Cover new scaffolded files in expected_files
- Remove pfb-imaging from test dependencies
- **runner**: Cover None and list branches of _collect_remote_protocols


## [0.2.0] - 2026-04-17

### Added

- Add StimelaMeta dataclass to keep track of stimela metadata (favour over old dict approach)

### Documentation

- Address copilot review on PR #74
- Add instructions for building image locally with apptainer
- Update README with more comprehensive contribution guidelines. Sync templates.

### Fixed

- **release**: Use conventional commit format for tbump version bumps
- Git add missing files


## [0.2.0rc2] - 2026-04-10

### Miscellaneous

- Update container image name

### Other

- Bump version to 0.2.0rc2
- Use pep440 type container tags instead of symver


## [0.2.0rc1] - 2026-04-09

### Added

- **init**: Update scaffolding templates for _container_image.py
- Replace entry-point lookup with _container_image module import
- **init**: Add git-cliff template and tbump integration for scaffolded projects
- Add git-cliff configuration for automated changelog generation
- **init**: Add git-cliff template and tbump integration for scaffolded projects
- Add git-cliff configuration for automated changelog generation

### CI

- Retarget update-cabs workflow to _container_image.py
- Retarget tbump container tag hooks to _container_image.py
- Integrate git-cliff into tbump release workflow
- Integrate git-cliff into tbump release workflow

### Documentation

- Update CLAUDE.md for _container_image.py, remove entry-point doc
- Add conventional commit guidance to CLAUDE.md for AI agents
- Add conventional commit guidelines and update contributing workflow
- Add conventional commit guidance to CLAUDE.md for AI agents
- Add conventional commit guidelines and update contributing workflow

### Fixed

- Fix failing test
- Address code review findings
- Remove spec-violating entry point and importlib_metadata dependency
- Improve cliff.toml template spacing and add deps(chore) parser
- Improve cliff.toml template spacing and add deps(chore) parser

### Miscellaneous

- Exlcude changelog from linting checks during pre-commit

### Other

- Bump version to 0.2.0rc1
- Update container name
- Modify tbump config to allow pre-releases and patches
- Use uvx to run git-cliff in tbump
- Address copilot comments
- Merge in gitcliff changes
- Streamline copilot instructions for reviews
- Simplify monolithic CLAUDE.md file and include rules
- Merge main
- Add git-cliff integration

### Testing

- Update container tag regex tests for _container_image.py syntax


## [0.1.8] - 2026-04-08

### Added

- Update templates for Container URL image discovery
- Generate get_container_image() call in container fallback

### Changed

- Use get_container_image() in generate_cabs
- Replace CWD-walk image discovery with importlib.metadata

### Dependencies

- Update uv-build requirement

### Fixed

- Manually revert to correct version [skip checks]
- Fix merge conflicts
- Fix PackageNotFoundError comment
- Clean up dead imports and docstring in runner.py

### Miscellaneous

- Final cleanup — fix stale docstring and shorten error message
- Update hip-cargo tbump.toml for Container URL workflow
- Regenerate hip-cargo CLI files with new fallback pattern

### Other

- Bump version to 0.1.8
- Address copilot comments
- Move image name to entry-points section in pyproject.toml
- Bump version to 0.1.8
- Attempt to [skip checks] again
- Attempt to [skip checks]
- Attempt to report job status even when CI is skipped
- Remove unnecessary tbump [[file]] check [skip ci]
- Update container name in pyproject.toml
- Address copilot comment
- Add tests for regex etc
- Simplify readme and update agentic instructions
- Sync to reflect new branch in metadata
- Add multi-line command for update-cabs workflow
- Add ruff as main dependency
- Copilot comments
- Sync with main
- Uv sync to update cabs
- Hardcode image in update-cabs workflow

### Testing

- Test pre-commit overwrite in pyproject.toml
- Test pre-commit overwrite in pyproject.toml
- Testing pre-commits


## [0.1.7] - 2026-03-28

### CI

- Bump actions/create-github-app-token in the github-actions group
- Bump actions/create-github-app-token in the github-actions group

### Documentation

- Document single vs multi CLI mode Typer behaviour

### Fixed

- Skip CI on cab update commits, address PR review feedback
- Fix formatting
- Fix Optional[...] for ... | None type parameters
- Skip CI on cab update commits, address PR review feedback
- Fix formatting
- Fix Optional[...] for ... | None type parameters
- Fix end message for init pp when cli-mode==single

### Other

- Bump version to 0.1.7


## [0.1.6] - 2026-03-13

### Fixed

- Fix tbump config -> only delete sentinel once cabs have been generated
- Fix uv.lock

### Miscellaneous

- Update cab image tags to latest [skip ci]

### Other

- Bump version to 0.1.6
- Revert tbump version bump manually
- Add quotes around wildcard in hip-cargo generate-cabs command in tbump
- Address copilot comments
- Remove scripts/generate_cabs.py and move functionality into core app
- Address copilot comments
- Also update image name in decorators when running generate-cabs script during pre-commit


## [0.1.5] - 2026-03-10

### CI

- Bump the github-actions group with 3 updates
- Bump actions/setup-python from 5 to 6 in the github-actions group

### Fixed

- Fix how defaults for special types are added to CLI
- Fix colons in help strings + add image name during pfb tests
- Fix merge conflicts from 0.1.4

### Miscellaneous

- Update cab image tags to latest [skip ci]

### Other

- Bump version to 0.1.5
- Rather let uv manage the lock file, just use a before_commit hook in tbump
- Add uv.lock to the list of versions tbump bumps
- Add a cron job every Monday and Thursday @ 2h30am UTC
- Prevent pull_request action triggering exclusively on the main branch
- Revert "Update github actions on clause"
- Update github actions on clause
- Address copilot comments
- Add backend fallback logic and keep track of rich_help_panel in stimela parameter metadata


## [0.1.4] - 2026-02-27

### CI

- Bump actions/create-github-app-token in the github-actions group

### Miscellaneous

- Update cab image tags to latest [skip ci]
- Update cab image tags to latest [skip ci]

### Other

- Bump version to 0.1.4
- Add ListStr dtypes and parsers etc. to avoid the clumsy comma separted string unpacking and document them. Update README.md with new Quick start and Quirks sections
- Use actions/setup-python to install python before running uv
- Remove uv.lock from gitignore template
- Separate git commit and git checkout commands in init command to allow for older git versions
- Expand ~ when project-name is passed in as str. Don't use _ in default cli_command
- Add container runner logic and backend options to generated functions to select backend. docker, podman, apptainer and singularity supported
- Pin uv version in actions
- Set up credentials in the init commit
- Add init command to initialise blank project structure


## [0.1.3] - 2026-02-10

### CI

- Bump the github-actions group across 1 directory with 2 updates

### Changed

- Complete LibCST migration and code quality improvements

### Dependencies

- Update uv-build requirement

### Fixed

- Fix circular tbump logic and remove unnecessary pre-commit hooks
- Fix automated ruff formatting of code
- Fix issues with _ vs -

### Miscellaneous

- Update cab image tags to latest [skip ci]
- Update cab image tags to latest [skip ci]

### Other

- Bump version to 0.1.3
- Update .github/workflows/update-cabs.yml
- Use privileged app to run update-cabs workflow
- Remove files filter from cab gen pre-commit
- Use tbump to also bump cab versions before pushing to PYPI
- Don't write empty info fields or put stimela dtype in help string
- Add '' around implicit content in cabs
- Install hip-cargo before regenerating cabs
- Add workflow to update ghcr image name on merge to main
- Address copilot comments
- Add copilot-instrictions.md
- Add stimela options dict to Annotated type hints
- Add stimela config dict to Annotated type hints
- Update actions cache to v5
- Don't use uv run when using ruff programmatically
- Check for Stimela dtype: in generate-function
- Add more stimela outputs
- Remove debug statements
- Check for must_exist
- Add additional stimela outputs in generate-function
- Simplify pfb rountrip test
- Add additional stimela params for output decorator
- Remove debug print statement
- Do not generate cabs in CI, simple push the container
- Workflow should not fail if cabs change in new branch
- Workflow should not fail if cabs change in new branch
- Format yaml info strings one sentence per line
- Respond to copilot review
- Add roundtrip test for pfb cabs
- Update stimela cabs to reference ghcr.io/landmanbester/hip-cargo:latest
- Update stimela cabs to version dependabot/github_actions/github-actions-80d2e6fa0b
- Update stimela cabs to reference ghcr.io/landmanbester/hip-cargo:latest
- Update stimela cabs to version stimelatests
- Address copilot comments
- Update stimela cabs to version stimelatests
- Generate branch name tag on push to PR
- Save package name in workflow output
- Remove double wildcard pattern
- Modify Dockerfile to not automatically invoke cargo
- Add update-cabs-and-publish workflow in favour of publish-container
- Add update-cabs-and-publish workflow in favour of publish-container
- Remove --pyprojecttoml in favour of --image
- Add update_readme 5
- Add update_readme 5
- Add update_readme 4
- Add update_readme 3
- Add update_readme 3
- Add update_readme 2
- Add code snippets 1
- Update GHCR link
- Readme edits
- Skip tests that require generate-function
- Push image on merge to main
- Sync without dev dependencies
- Try auto document README
- Reorder to place outputs last
- Generate-cab -> generate-cabs and allow wildcard inputs. Use ast to avoid installing package
- Make output_path positional
- Start adding tests that actually test if stimela can pull and run the containers specified as image: ghcr.io/githubid/package:version

### Testing

- Test pre-commit generate-cabs branch name again
- Test branch renaming in pre-commit hooks
- Tests to readme


## [0.1.2] - 2025-11-17

### Other

- Bump version to 0.1.2
- Also downgrade version in __init__.py, test on python3.13
- Roll back version
- Use pypi enviroment in publish workflow
- Bump version to 0.1.2
- Update lock file


## [0.1.1] - 2025-11-16

### Fixed

- Fix sha/tag setting in publish =-container

### Other

- Bump version to 0.1.1
- Dfr


## [0.1.0] - 2025-11-14

### CI

- Bump docker/build-push-action in the github-actions group
- Bump astral-sh/setup-uv from 6 to 7 in the github-actions group

### Fixed

- Fix project url config
- Fix formatting errors
- Fix formatting
- Fix cab generation script

### Other

- Bump version to 0.1.0
- Add metadata
- Use Path | None
- Add round trip conversion test
- Update ruff version in pre-commit hooks
- Add pre-commit hooks
- Restructure into hip-cargo format
- Update README.md
- Update .github/workflows/publish-container.yml
- Update Dockerfile
- Add dockerfile and publish-container workflow
- Add instructions for associating a container on ghcr.io with package
- Add .devcontainer for codespaces
- Updates generate-function command
- Handle Optional
- Rewrite tests for new functionality


## [0.0.2] - 2025-10-13

### CI

- Bump astral-sh/setup-uv from 6 to 7 in the github-actions group
- Bump the github-actions group with 2 updates

### Dependencies

- Update uv-build requirement from <0.9.0,>=0.8.3 to >=0.8.3,<0.10.0

### Fixed

- Fix tbump config
- Fix formatting
- Fix formatting again
- Fix Option(None, ...) bug

### Other

- Bump version to 0.0.2
- Update lock file
- Reset version
- Add publish workflow
- Formatting
- Check in callbacks
- Add callbacks module
- Update readme
- Remove ipdb
- Convert apps to use Annotated style
- Remove failing security scan step from CI
- Format with ruff
- Simplify test suite
- Update CLAUDE.md file
- Update readme and fix function generator
- Fix cab_to_function
- Set up testing and CI
- Add functionality for annotated type hints
- Initial implementation of hip-cargo cab generator
- Initial commit


[0.5.0]: https://github.com/landmanbester/hip-cargo/compare/v0.5.0rc2...v0.5.0
[0.5.0rc2]: https://github.com/landmanbester/hip-cargo/compare/v0.5.0rc1...v0.5.0rc2
[0.5.0rc1]: https://github.com/landmanbester/hip-cargo/compare/v0.4.0...v0.5.0rc1
[0.4.0]: https://github.com/landmanbester/hip-cargo/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/landmanbester/hip-cargo/compare/v0.2.2...v0.3.0
[0.2.2]: https://github.com/landmanbester/hip-cargo/compare/v0.2.1...v0.2.2
[0.2.1]: https://github.com/landmanbester/hip-cargo/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/landmanbester/hip-cargo/compare/v0.2.0rc2...v0.2.0
[0.2.0rc2]: https://github.com/landmanbester/hip-cargo/compare/v0.2.0rc1...v0.2.0rc2
[0.2.0rc1]: https://github.com/landmanbester/hip-cargo/compare/v0.1.8...v0.2.0rc1
[0.1.8]: https://github.com/landmanbester/hip-cargo/compare/v0.1.7...v0.1.8
[0.1.7]: https://github.com/landmanbester/hip-cargo/compare/v0.1.6...v0.1.7
[0.1.6]: https://github.com/landmanbester/hip-cargo/compare/v0.1.5...v0.1.6
[0.1.5]: https://github.com/landmanbester/hip-cargo/compare/v0.1.4...v0.1.5
[0.1.4]: https://github.com/landmanbester/hip-cargo/compare/v0.1.3...v0.1.4
[0.1.3]: https://github.com/landmanbester/hip-cargo/compare/v0.1.2...v0.1.3
[0.1.2]: https://github.com/landmanbester/hip-cargo/compare/v0.1.1...v0.1.2
[0.1.1]: https://github.com/landmanbester/hip-cargo/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/landmanbester/hip-cargo/compare/v0.0.2...v0.1.0
[0.0.2]: https://github.com/landmanbester/hip-cargo/releases/tag/v0.0.2

