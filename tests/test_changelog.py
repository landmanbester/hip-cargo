"""Render the changelog with hip-cargo's and the template's ``cliff.toml`` (#146).

git-cliff builds the context offline from a scratch repo, so the config's
preprocessors run; the test then adds the PR data a GitHub lookup would supply
and renders it with the config's body template.
"""

import json
import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

# Subject -> the PR GitHub would report for the commit (None: no PR data).
COMMITS = {
    "fix: squash merged (#5)": 5,
    "fix: issue reference in a merge-commit repo (#3)": 8,
    "fix: no PR data (#9)": None,
}


def _run(*args: str, cwd: Path) -> str:
    # Ignore the developer's git config (signing, hooks) and supply a committer.
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    env |= {f"GIT_{role}_{field}": "t" for role in ("AUTHOR", "COMMITTER") for field in ("NAME", "EMAIL")}
    return subprocess.run(args, cwd=cwd, env=env, check=True, capture_output=True, text=True).stdout


@pytest.mark.parametrize(
    "config", [ROOT / "cliff.toml", ROOT / "src" / "hip_cargo" / "templates" / "cliff.toml"], ids=["own", "template"]
)
def test_changelog_drops_only_the_commits_own_pr_suffix(config: Path, tmp_path: Path) -> None:
    """A squash merge's " (#N)" gives way to the PR link; every other "(#N)" stays."""
    _run("git", "init", "-q", cwd=tmp_path)
    for subject in COMMITS:
        _run("git", "commit", "-q", "--allow-empty", "-m", subject, cwd=tmp_path)

    # The context holds each message after preprocessing, without its "fix: " prefix.
    releases = json.loads(_run("git-cliff", "--config", str(config), "--offline", "--context", cwd=tmp_path))
    for commit in releases[0]["commits"]:
        pr_number = COMMITS.get(f"fix: {commit['message']}")
        if pr_number is not None:
            commit["remote"] = {**commit["github"], "pr_number": pr_number}
    context = tmp_path / "context.json"
    context.write_text(json.dumps(releases))

    changelog = _run(
        "git-cliff", "--config", str(config), "--from-context", str(context), "--strip", "all", cwd=tmp_path
    )
    entries = sorted(line for line in changelog.splitlines() if line.startswith("- "))
    assert len(entries) == 3, changelog
    merge_commit, no_pr, squash = entries
    assert merge_commit.startswith("- Issue reference in a merge-commit repo (#3) ([#8](")
    assert no_pr == "- No PR data (#9)"
    assert squash.startswith("- Squash merged ([#5](") and squash.endswith("/pull/5))")
