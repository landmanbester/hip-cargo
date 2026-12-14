"""Guard the ``hip-cargo init`` templates against drifting from hip-cargo's own config.

The templates mirror hip-cargo's own workflows and tooling, but a bump to the
real files (by hand, or a Dependabot security update) leaves the copies under
``src/hip_cargo/templates`` behind silently. These tests fail as soon as the two disagree.
"""

import json
import re
import tomllib
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "src" / "hip_cargo" / "templates"

WORKFLOWS = ["ci.yml", "publish.yml", "publish-container.yml"]


def _uses(path: Path) -> set[str]:
    return set(re.findall(r"uses:\s*(\S+)", path.read_text()))


def _precommit_revs(text: str) -> dict[str, str]:
    """Map each pre-commit repo URL to its pinned rev."""
    return dict(re.findall(r"repo:\s*(\S+)\s*\n\s*rev:\s*(\S+)", text))


@pytest.mark.parametrize(
    "template",
    sorted(p for p in TEMPLATES.rglob("*") if p.suffix in {".toml", ".yml", ".yaml", ".json"}),
    ids=lambda p: str(p.relative_to(TEMPLATES)),
)
def test_structured_templates_parse(template: Path):
    """Templates must stay valid before substitution; GitHub's dependency graph parses them as-is."""
    if template.suffix == ".toml":
        tomllib.loads(template.read_text())
    elif template.suffix == ".json":
        json.loads(template.read_text())
    else:
        yaml.safe_load(template.read_text())


@pytest.mark.parametrize("workflow", WORKFLOWS)
def test_workflow_action_versions_match(workflow: str):
    assert _uses(TEMPLATES / "workflows" / workflow) == _uses(ROOT / ".github" / "workflows" / workflow)


def test_dependabot_config_matches():
    assert (TEMPLATES / "dependabot.yml").read_text() == (ROOT / ".github" / "dependabot.yml").read_text()


def test_template_requirements_are_pep508():
    """GitHub's dependency graph rejects the whole file if any requirement is not PEP 508."""
    from packaging.requirements import Requirement

    project = tomllib.loads((TEMPLATES / "pyproject.toml").read_text())
    reqs = project["project"]["dependencies"] + project["build-system"]["requires"]
    for extra in project["project"].get("optional-dependencies", {}).values():
        reqs += extra
    for req in reqs:
        Requirement(req)


def test_template_hip_cargo_floor_is_current_release():
    """tbump bumps this floor alongside __version__; generated code needs the release that wrote it."""
    from hip_cargo import __version__

    deps = tomllib.loads((TEMPLATES / "pyproject.toml").read_text())["project"]["dependencies"]
    assert f"hip-cargo>={__version__}" in deps


def test_build_requirements_match():
    """The template's build requirements are kept equal to hip-cargo's own."""
    own = tomllib.loads((ROOT / "pyproject.toml").read_text())["build-system"]["requires"]
    template = tomllib.loads((TEMPLATES / "pyproject.toml").read_text())["build-system"]["requires"]
    assert template == own


def test_precommit_revs_match():
    from hip_cargo.core.init import _CONVENTIONAL_PRECOMMIT_BLOCK

    own = _precommit_revs((ROOT / ".pre-commit-config.yaml").read_text())
    template = _precommit_revs((TEMPLATES / "pre-commit-config.yaml").read_text() + _CONVENTIONAL_PRECOMMIT_BLOCK)
    assert template == own


@pytest.mark.parametrize(
    "config", [TEMPLATES / "pre-commit-config.yaml", ROOT / ".pre-commit-config.yaml"], ids=["template", "own"]
)
def test_precommit_ruff_is_the_locked_ruff(config: Path) -> None:
    """The ruff hooks run `uv run --no-sync ruff`, so they format exactly like CI and generate-function.

    A pinned `astral-sh/ruff-pre-commit` rev drifts from uv.lock whenever ruff moves
    (#119), and nothing can bump the two together.
    """
    repos = yaml.safe_load(config.read_text())["repos"]
    assert all("ruff-pre-commit" not in repo["repo"] for repo in repos)
    hooks = {hook["id"]: hook for repo in repos if repo["repo"] == "local" for hook in repo["hooks"]}
    assert hooks["ruff-check"]["entry"] == "uv run --no-sync ruff check --fix --force-exclude"
    assert hooks["ruff-format"]["entry"] == "uv run --no-sync ruff format --force-exclude"


def test_publish_container_matches_template():
    """hip-cargo's own publish-container workflow is the template with the default branch filled in."""
    template = (TEMPLATES / "workflows" / "publish-container.yml").read_text()
    own = (ROOT / ".github" / "workflows" / "publish-container.yml").read_text()
    assert template.replace("<DEFAULT_BRANCH>", "main") == own


def test_publish_container_never_runs_on_pull_requests():
    """Feature-branch images are built on manual dispatch only, never on PR pushes."""
    triggers = yaml.safe_load((TEMPLATES / "workflows" / "publish-container.yml").read_text())[True]
    assert "pull_request" not in triggers
    assert "workflow_dispatch" in triggers


def test_publish_container_groups_runs_by_commit() -> None:
    """A release commit's branch and tag runs share a group, so they build one image between them.

    Keyed on the ref, they would sit in two groups and each build the missing tag, with different
    digests. GitHub replaces a waiting run with a newer one in the same group, even without
    cancel-in-progress, so runs of different commits must not share one either.
    """
    workflow = yaml.safe_load((TEMPLATES / "workflows" / "publish-container.yml").read_text())
    assert workflow["concurrency"] == {
        "group": "publish-container-${{ inputs.commit || github.sha }}",
        "cancel-in-progress": False,
    }


def test_publish_container_dispatch_builds_the_commit_it_is_given() -> None:
    """A dispatch builds any commit's image, so a missing one can be built where every backend finds it."""
    workflow = yaml.safe_load((TEMPLATES / "workflows" / "publish-container.yml").read_text())
    commit_input = workflow[True]["workflow_dispatch"]["inputs"]["commit"]
    assert commit_input["required"] is False
    assert workflow["env"]["COMMIT"] == "${{ inputs.commit || github.sha }}"
    checkouts = [
        step
        for job in workflow["jobs"].values()
        for step in job["steps"]
        if step.get("uses", "").startswith("actions/checkout")
    ]
    assert checkouts
    assert all(step["with"]["ref"] == "${{ env.COMMIT }}" for step in checkouts)


def _floor(pyproject: Path) -> str:
    requires = tomllib.loads(pyproject.read_text())["project"]["requires-python"]
    assert requires.startswith(">="), requires
    return requires[2:].split(",")[0].strip()


def _version_key(v: str) -> tuple[int, ...]:
    return tuple(map(int, v.split(".")))


@pytest.mark.parametrize("pyproject", [TEMPLATES / "pyproject.toml", ROOT / "pyproject.toml"], ids=["template", "own"])
def test_requires_python_floor_is_at_least_3_11(pyproject: Path) -> None:
    """hip-cargo-plugins' git hooks need ``tomllib``; the floor rule in testing-and-ci.md gives both reasons."""
    assert _version_key(_floor(pyproject)) >= (3, 11)


@pytest.mark.parametrize(
    ("ci", "pyproject"),
    [
        (TEMPLATES / "workflows" / "ci.yml", TEMPLATES / "pyproject.toml"),
        (ROOT / ".github" / "workflows" / "ci.yml", ROOT / "pyproject.toml"),
    ],
    ids=["template", "own"],
)
def test_ci_tests_the_oldest_supported_python(ci: Path, pyproject: Path) -> None:
    """The lightweight and full installs share one floor, so the full test matrix starts there."""
    matrix = yaml.safe_load(ci.read_text())["jobs"]["test"]["strategy"]["matrix"]
    assert min(matrix["python-version"], key=_version_key) == _floor(pyproject)


@pytest.mark.parametrize(
    ("ci", "pyproject"),
    [
        (TEMPLATES / "workflows" / "ci.yml", TEMPLATES / "pyproject.toml"),
        (ROOT / ".github" / "workflows" / "ci.yml", ROOT / "pyproject.toml"),
    ],
    ids=["template", "own"],
)
def test_classifiers_list_every_python_the_ci_matrix_spans(ci: Path, pyproject: Path) -> None:
    """CI tests only the oldest and newest Python, and takes every minor version between them as supported."""
    matrix_versions = yaml.safe_load(ci.read_text())["jobs"]["test"]["strategy"]["matrix"]["python-version"]
    oldest_minor = _version_key(min(matrix_versions, key=_version_key))[1]
    newest_minor = _version_key(max(matrix_versions, key=_version_key))[1]
    prefix = "Programming Language :: Python :: 3."
    classifiers = tomllib.loads(pyproject.read_text())["project"]["classifiers"]
    listed_minors = sorted(int(c.removeprefix(prefix)) for c in classifiers if c.startswith(prefix))
    assert listed_minors == list(range(oldest_minor, newest_minor + 1))


def test_template_ci_runs_lightweight_install_at_the_floor():
    """The lightweight job runs the CLI without the ``full`` extra on the floor Python."""
    jobs = yaml.safe_load((TEMPLATES / "workflows" / "ci.yml").read_text())["jobs"]
    floor = _floor(TEMPLATES / "pyproject.toml")
    setup = [s for s in jobs["lightweight"]["steps"] if s.get("uses", "").startswith("actions/setup-python")]
    assert [s["with"]["python-version"] for s in setup] == [floor]
    assert jobs["lightweight"]["name"] == f"Lightweight install ({floor})"


def _setup_python_versions(workflow: Path) -> list[str]:
    """The literal Python versions a workflow's setup-python steps install, skipping expressions like the matrix's."""
    jobs = yaml.safe_load(workflow.read_text())["jobs"].values()
    steps = [step for job in jobs for step in job.get("steps", [])]
    versions = [s["with"]["python-version"] for s in steps if s.get("uses", "").startswith("actions/setup-python")]
    return [v for v in versions if not v.startswith("${{")]


@pytest.mark.parametrize(
    ("workflows", "pyproject"),
    [
        (TEMPLATES / "workflows", TEMPLATES / "pyproject.toml"),
        (ROOT / ".github" / "workflows", ROOT / "pyproject.toml"),
    ],
    ids=["template", "own"],
)
def test_no_workflow_sets_up_a_python_below_the_floor(workflows: Path, pyproject: Path) -> None:
    """A floor raise must reach every job, not only the test matrix."""
    floor = _floor(pyproject)
    setups_below_floor = [
        f"{workflow.name}: {version}"
        for workflow in sorted(workflows.glob("*.yml"))
        for version in _setup_python_versions(workflow)
        if _version_key(version) < _version_key(floor)
    ]
    assert not setups_below_floor, f"raise these to the {floor} floor"


def test_publish_container_labels_every_architecture_image() -> None:
    """Labels live in each image's config, so the per-arch build must set them (merge only tags).

    Lost when the build was split per architecture (#121); tags, labels and
    annotations now come from one ``meta`` job so they cannot disagree.
    """
    jobs = yaml.safe_load((TEMPLATES / "workflows" / "publish-container.yml").read_text())["jobs"]
    image_build = next(s for s in jobs["build"]["steps"] if s.get("id") == "image_build")
    assert image_build["with"]["labels"] == "${{ needs.meta.outputs.labels }}"
    assert "meta" in jobs["build"]["needs"] and "meta" in jobs["merge"]["needs"]
    manifest = next(s for s in jobs["merge"]["steps"] if s["name"] == "Create multi-arch manifest")
    assert manifest["env"]["ANNOTATIONS"] == "${{ needs.meta.outputs.annotations }}"
    assert "--annotation" in manifest["run"]
    assert not any("metadata-action" in s.get("uses", "") for s in jobs["merge"]["steps"])


@pytest.mark.parametrize("dockerfile", [TEMPLATES / "Dockerfile", ROOT / "Dockerfile"], ids=["template", "own"])
def test_dockerfile_installs_from_the_lock(dockerfile: Path) -> None:
    """Both architectures must get the locked versions, not resolve independently."""
    text = dockerfile.read_text()
    assert "COPY pyproject.toml uv.lock ./" in text
    assert "uv export --locked --no-dev" in text
    assert "uv pip install --system --no-cache --no-deps ." in text


@pytest.mark.parametrize("dockerfile", [TEMPLATES / "Dockerfile", ROOT / "Dockerfile"], ids=["template", "own"])
def test_dockerfile_installs_without_the_image_version_file(dockerfile: Path) -> None:
    """The build context is no git checkout, so the build hook can't write the file; the image never reads it."""
    text = dockerfile.read_text()
    skip = "ARG HIP_CARGO_PLUGINS_SKIP_IMAGE_VERSION_FILE=1"
    install = "RUN uv pip install --system --no-cache --no-deps ."
    assert skip in text and install in text
    assert text.index(skip) < text.index(install)


@pytest.mark.parametrize(
    ("dockerfile", "pyproject"),
    [(TEMPLATES / "Dockerfile", TEMPLATES / "pyproject.toml"), (ROOT / "Dockerfile", ROOT / "pyproject.toml")],
    ids=["template", "own"],
)
def test_image_sources_are_what_the_dockerfile_copies(dockerfile: Path, pyproject: Path) -> None:
    """The build context holds only the image sources, which the derived tag hashes.

    A file the Dockerfile copies but the image sources leave out breaks the image build, and
    publish-container first runs after the merge.
    """
    copy_sources = re.findall(r"^COPY (?!--from=)(.+) \S+$", dockerfile.read_text(), re.MULTILINE)
    copied = {source.rstrip("/") for sources in copy_sources for source in sources.split()}
    settings = tomllib.loads(pyproject.read_text())["tool"]["hatch"]["build"]["hooks"]["image-version"]
    assert sorted(settings["image-sources"]) == sorted(copied | {"Dockerfile"})


@pytest.mark.parametrize("dockerfile", [TEMPLATES / "Dockerfile", ROOT / "Dockerfile"], ids=["template", "own"])
def test_dockerfile_uv_is_a_named_stage(dockerfile: Path) -> None:
    """uv's version lives on one FROM line (the uv drift test reads it), not in `COPY --from=<image>`."""
    text = dockerfile.read_text()
    assert re.search(r"^FROM ghcr\.io/astral-sh/uv:\d+\.\d+\.\d+ AS uv$", text, re.MULTILINE)
    assert "COPY --from=uv " in text
    assert "COPY --from=ghcr.io" not in text


def test_dependabot_opens_security_updates_only() -> None:
    """A limit of 0 stops version-update PRs; security updates ignore it.

    Docker has no Dependabot security updates, so it has no entry.
    """
    updates = yaml.safe_load((TEMPLATES / "dependabot.yml").read_text())["updates"]
    assert {u["package-ecosystem"] for u in updates} == {"uv", "github-actions"}
    for update in updates:
        assert update["open-pull-requests-limit"] == 0, update["package-ecosystem"]
        # `allow` would filter security updates too.
        assert "allow" not in update, update["package-ecosystem"]


def test_template_dockerfile_uses_the_same_uv_as_hip_cargo() -> None:
    """A bump to the root Dockerfile's uv stage must reach the template in the same change."""
    pattern = re.compile(r"^FROM ghcr\.io/astral-sh/uv:(\S+) AS uv$", re.MULTILINE)
    own = pattern.search((ROOT / "Dockerfile").read_text()).group(1)
    template = pattern.search((TEMPLATES / "Dockerfile").read_text()).group(1)
    assert template == own, f"set the uv stage in templates/Dockerfile to {own}"


@pytest.mark.parametrize(
    "ci", [TEMPLATES / "workflows" / "ci.yml", ROOT / ".github" / "workflows" / "ci.yml"], ids=["template", "own"]
)
def test_ci_runs_on_pull_requests_only(ci: Path) -> None:
    """A merge is not re-tested (its PR passed), and only PRs into the default or dev-* branches run."""
    text = ci.read_text()
    triggers = yaml.safe_load(text)[True]
    assert set(triggers) == {"pull_request", "workflow_dispatch"}
    assert "dev-*" in triggers["pull_request"]["branches"]
    assert "SKIP_CHECKS" not in text, "a [skip checks] gate lets a PR report green required checks without running them"


@pytest.mark.parametrize(
    "config",
    [TEMPLATES / "pre-commit-config.yaml", ROOT / ".pre-commit-config.yaml"],
    ids=["template", "own"],
)
def test_hooks_run_the_locked_hip_cargo(config: Path) -> None:
    """A global or pipx hip-cargo of another version would regenerate the cabs differently."""
    calls = [line for line in config.read_text().splitlines() if "hip-cargo generate-cabs" in line]
    assert calls and all("uv run --no-sync hip-cargo generate-cabs" in line for line in calls), calls


def _find_cab_check_step(ci: Path) -> dict:
    """The Code Quality step that fails a PR whose cabs differ from what the generate-cabs hook writes."""
    steps = yaml.safe_load(ci.read_text())["jobs"]["quality"]["steps"]
    (step,) = [step for step in steps if "pre-commit run generate-cabs" in step.get("run", "")]
    return step


@pytest.mark.parametrize(
    ("ci", "precommit"),
    [
        (TEMPLATES / "workflows" / "ci.yml", TEMPLATES / "pre-commit-config.yaml"),
        (ROOT / ".github" / "workflows" / "ci.yml", ROOT / ".pre-commit-config.yaml"),
    ],
    ids=["template", "own"],
)
def test_ci_checks_the_cabs_with_the_generate_cabs_hook(ci: Path, precommit: Path) -> None:
    """CI reruns the hook rather than its own copy of the command, so the two can't drift.

    Nothing regenerates the cabs after a merge, so a commit that skipped the hook must fail here.
    """
    hooks = [hook["id"] for repo in yaml.safe_load(precommit.read_text())["repos"] for hook in repo["hooks"]]
    assert "generate-cabs" in hooks
    assert "pre-commit run generate-cabs --all-files" in _find_cab_check_step(ci)["run"]


def test_ci_cab_check_matches_template() -> None:
    """hip-cargo's own cab check is the template's."""
    template = _find_cab_check_step(TEMPLATES / "workflows" / "ci.yml")
    own = _find_cab_check_step(ROOT / ".github" / "workflows" / "ci.yml")
    assert template == own


@pytest.mark.parametrize(
    "publish",
    [TEMPLATES / "workflows" / "publish.yml", ROOT / ".github" / "workflows" / "publish.yml"],
    ids=["template", "own"],
)
def test_pypi_publish_waits_for_the_test_suite(publish: Path) -> None:
    """CI never sees the tbump release commit, so the release workflow must test it."""
    jobs = yaml.safe_load(publish.read_text())["jobs"]
    assert {"quality", "test"} <= set(jobs["publish"]["needs"])
    assert any("pytest" in step.get("run", "") for step in jobs["test"]["steps"])


@pytest.mark.parametrize(
    "workflows", [TEMPLATES / "workflows", ROOT / ".github" / "workflows"], ids=["template", "own"]
)
def test_release_tests_run_on_the_newest_ci_python(workflows: Path) -> None:
    """The release commit is tested once, so it gets the newest Python the PR matrix covers."""
    newest = max(
        yaml.safe_load((workflows / "ci.yml").read_text())["jobs"]["test"]["strategy"]["matrix"]["python-version"],
        key=_version_key,
    )
    test = yaml.safe_load((workflows / "publish.yml").read_text())["jobs"]["test"]
    setup = [s["with"]["python-version"] for s in test["steps"] if s.get("uses", "").startswith("actions/setup-python")]
    assert test["env"]["UV_PYTHON"] == newest
    assert setup in ([], [newest])


@pytest.mark.parametrize(
    "config", [TEMPLATES / "pre-commit-config.yaml", ROOT / ".pre-commit-config.yaml"], ids=["template", "own"]
)
def test_hooks_run_once_per_commit(config: Path) -> None:
    """With two installed hook types, a hook without ``stages`` would also run again at commit-msg."""
    data = yaml.safe_load(config.read_text())
    assert data["default_install_hook_types"] == ["pre-commit", "commit-msg"]
    assert data["default_stages"] == ["pre-commit"]


def test_cliff_body_matches_template() -> None:
    """hip-cargo renders its changelog entries with the template's body and preprocessors."""
    own, template = (tomllib.loads(p.read_text()) for p in (ROOT / "cliff.toml", TEMPLATES / "cliff.toml"))
    assert own["changelog"]["body"] == template["changelog"]["body"]
    assert own["git"]["commit_preprocessors"] == template["git"]["commit_preprocessors"]
