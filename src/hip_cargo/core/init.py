"""Core logic for initializing a new hip-cargo project."""

import datetime
import re
import subprocess
from pathlib import Path

from hip_cargo.templates import TEMPLATES_DIR


def init(
    project_name: str,
    github_user: str,
    description: str = "A Python project",
    author_name: str | None = None,
    author_email: str | None = None,
    cli_command: str | None = None,
    initial_version: str = "0.0.0",
    license_type: str = "MIT",
    cli_mode: str = "multi",
    default_branch: str = "main",
    auto_changelog: bool = False,
    project_dir: Path | None = None,
) -> None:
    """Initialize a new hip-cargo project.

    Args:
        project_name: Hyphenated project name (e.g. "my-project").
        github_user: GitHub username or organization.
        description: Short project description.
        author_name: Author name (auto-detected from git config if None).
        author_email: Author email (auto-detected from git config if None).
        cli_command: CLI entry point name (derived from project_name if None).
        initial_version: Starting version string.
        license_type: License type (MIT, Apache-2.0, BSD-3-Clause).
        cli_mode: CLI mode (single or multi).
        default_branch: Default git branch name.
        auto_changelog: Enable git-cliff changelog and conventional commit enforcement.
        project_dir: Output directory (defaults to ./<project_name>/).
    """
    # Derive values
    project_name = Path(project_name).expanduser().resolve()
    package_name = project_name.name.replace("-", "_")
    if project_dir is None:
        project_dir = project_name
    if not isinstance(project_dir, Path):
        project_dir = Path(project_dir).expanduser().resolve()
    project_name = project_name.name  # Use the final directory name as the project name
    github_url = f"https://github.com/{github_user}/{project_name}"
    if cli_command is None:
        cli_command = project_name
    year = str(datetime.datetime.now().year)
    # Image names must be lowercase, and a GitHub owner may have capitals.
    registry = f"ghcr.io/{github_user.lower()}"

    # Auto-detect author info from git config
    if author_name is None:
        author_name = _get_git_config("user.name") or "Author Name"
    if author_email is None:
        author_email = _get_git_config("user.email") or "author@example.com"

    # Validate project_dir doesn't exist
    if project_dir.exists():
        raise RuntimeError(f"Directory already exists: {project_dir}")
    _check_hooks_path_unset()

    # Build substitution dict
    subs = {
        "<PROJECT_NAME>": project_name,
        "<PACKAGE_NAME>": package_name,
        "<GITHUB_USER>": github_user,
        "<GITHUB_URL>": github_url,
        "<REGISTRY>": registry,
        "<DESCRIPTION>": description,
        "<AUTHOR_NAME>": author_name,
        "<AUTHOR_EMAIL>": author_email,
        "<CLI_COMMAND>": cli_command,
        "<INITIAL_VERSION>": initial_version,
        "<LICENSE_TYPE>": license_type,
        "<YEAR>": year,
        "<DEFAULT_BRANCH>": default_branch,
    }

    # Create directory tree
    src_pkg = project_dir / "src" / package_name
    for d in [
        src_pkg / "cli",
        src_pkg / "core",
        src_pkg / "cabs",
        project_dir / "tests",
        project_dir / ".github" / "workflows",
        project_dir / ".devcontainer",
        project_dir / ".claude" / "rules",
    ]:
        d.mkdir(parents=True, exist_ok=True)

    # Write template files
    _write_template("CLAUDE.md", project_dir / "CLAUDE.md", subs)
    for rule in ("architecture", "python-standards", "testing-and-ci"):
        _write_template(
            f"claude/rules/{rule}.md",
            project_dir / ".claude" / "rules" / f"{rule}.md",
            subs,
        )
    _write_template("pyproject.toml", project_dir / "pyproject.toml", subs)
    _write_tbump(project_dir / "tbump.toml", subs, auto_changelog=auto_changelog)
    if auto_changelog:
        _write_template("cliff.toml", project_dir / "cliff.toml", subs)
    _write_template("Dockerfile", project_dir / "Dockerfile", subs)
    _write_precommit(project_dir / ".pre-commit-config.yaml", subs, auto_changelog=auto_changelog)
    _write_template("gitignore", project_dir / ".gitignore", subs)
    _write_template("python-version", project_dir / ".python-version", subs)
    _write_template("dependabot.yml", project_dir / ".github" / "dependabot.yml", subs)
    _write_template("CODEOWNERS", project_dir / ".github" / "CODEOWNERS", subs)
    _write_template("devcontainer/devcontainer.json", project_dir / ".devcontainer" / "devcontainer.json", subs)

    # Workflow files
    _write_template("workflows/ci.yml", project_dir / ".github" / "workflows" / "ci.yml", subs)
    _write_template("workflows/publish.yml", project_dir / ".github" / "workflows" / "publish.yml", subs)
    _write_template(
        "workflows/publish-container.yml", project_dir / ".github" / "workflows" / "publish-container.yml", subs
    )
    _write_template("workflows/update-cabs.yml", project_dir / ".github" / "workflows" / "update-cabs.yml", subs)

    # CLI __init__.py based on cli_mode
    cli_template = "cli_single.py" if cli_mode == "single" else "cli_multi.py"
    _write_template(cli_template, src_pkg / "cli" / "__init__.py", subs)

    # Onboard CLI and core
    _write_template("onboard_cli.py", src_pkg / "cli" / "onboard.py", subs)
    _write_template("onboard_core.py", src_pkg / "core" / "onboard.py", subs)

    # License file
    license_file_map = {
        "MIT": "licenses/mit.txt",
        "Apache-2.0": "licenses/apache-2.0.txt",
        "BSD-3-Clause": "licenses/bsd-3-clause.txt",
    }
    license_template = license_file_map.get(license_type)
    if license_template and (TEMPLATES_DIR / license_template).exists():
        _write_template(license_template, project_dir / "LICENSE", subs)

    # Write generated files (inline content)
    _write_file(
        src_pkg / "__init__.py",
        f'"""{description}"""\n\n__version__ = "{initial_version}"\n\n__all__ = ["__version__"]\n',
    )
    _write_file(src_pkg / "core" / "__init__.py", f'"""Core implementations for {project_name}."""\n')
    _write_file(src_pkg / "cabs" / "__init__.py", '"""Generated Stimela cab definitions."""\n')
    _write_file(
        src_pkg / "_container_image.py",
        (
            f'CONTAINER_IMAGE = "{registry}/{project_name}:latest"\n'
            "\n"
            "# Optional GPU passthrough for the container-fallback path.\n"
            '# Set GPU = True for a CUDA/GPU image, or "auto" to request a GPU only\n'
            "# when one is detected (and, for docker/podman, the NVIDIA Container\n"
            "# Toolkit is present). Absent => no GPU flags (the default).\n"
            "# GPU = True\n"
            "\n"
            "# Optional per-backend extra arguments, passed verbatim to the container\n"
            '# runtime during fallback. Example: RUN_ARGS_APPTAINER = ["--ipc=host"].\n'
            "# RUN_ARGS_DOCKER = []\n"
            "# RUN_ARGS_PODMAN = []\n"
            "# RUN_ARGS_APPTAINER = []\n"
            "# RUN_ARGS_SINGULARITY = []\n"
        ),
    )
    _write_file(project_dir / "tests" / "__init__.py", "")
    _write_template("test_roundtrip.py", project_dir / "tests" / "test_roundtrip.py", subs)
    _write_file(
        project_dir / "tests" / "test_install.py",
        f"def test_import():\n"
        f"    import {package_name}\n\n"
        f'    assert hasattr({package_name}, "__version__")\n\n\n'
        f"def test_version_is_string():\n"
        f"    from {package_name} import __version__\n\n"
        f"    assert isinstance(__version__, str)\n",
    )
    _write_file(
        project_dir / "README.md",
        f"# {project_name}\n\n"
        f"{description}\n\n"
        f"## Installation\n\n"
        f"```bash\n"
        f"pip install {project_name}\n"
        f"```\n\n"
        f"## Usage\n\n"
        f"```bash\n"
        f"{cli_command} --help\n"
        f"```\n",
    )

    # Post-generation steps. hip-cargo-plugins' build hook refuses to install before the first
    # commit, so the scaffold is committed before `uv sync`, which writes the image version file
    # and adds the plugin's git hooks.
    print(f"\nProject created at: {project_dir}\n")

    _git_init(default_branch, cwd=project_dir)
    _run_command(["git", "config", "user.name", author_name], cwd=project_dir)
    _run_command(["git", "config", "user.email", author_email], cwd=project_dir)
    _run_command(["git", "add", "."], cwd=project_dir)
    _run_command(["git", "commit", "-m", "chore: initial project scaffold"], cwd=project_dir)
    _run_command(["uv", "sync", "--group", "dev"], cwd=project_dir)
    _run_command(["uv", "run", "pytest", "tests/test_install.py", "-v"], cwd=project_dir)
    _run_command(
        [
            "uv",
            "run",
            "hip-cargo",
            "generate-cabs",
            "--module",
            f"src/{package_name}/cli/onboard.py",
            "--output-dir",
            f"src/{package_name}/cabs/",
        ],
        cwd=project_dir,
    )
    _run_command(["uv", "run", "ruff", "format", "."], cwd=project_dir)
    _run_command(["uv", "run", "ruff", "check", ".", "--fix"], cwd=project_dir)
    # One commit holds everything. The amend's post-rewrite hook points the image version file at
    # that commit's image.
    _run_command(["git", "add", "."], cwd=project_dir)
    _run_command(["git", "commit", "--amend", "--no-edit"], cwd=project_dir)
    # default_install_hook_types in .pre-commit-config.yaml wires up both the
    # pre-commit and commit-msg stages, so a plain install covers the
    # conventional-pre-commit hook when --auto-changelog is enabled.
    _run_command(["uv", "run", "pre-commit", "install"], cwd=project_dir)

    print(f"\nDone! Project '{project_name}' is ready at {project_dir}")
    print(f"\n  cd {project_dir}")
    if cli_mode == "single":
        print(f"  uv run {cli_command}")
    else:
        print(f"  uv run {cli_command} onboard")
    print("\nto see setup instructions for CI/CD and publishing.")


_CONVENTIONAL_PRECOMMIT_BLOCK = """\

  - repo: https://github.com/compilerla/conventional-pre-commit
    rev: v4.1.0
    hooks:
      - id: conventional-pre-commit
        stages: [commit-msg]
        args:
          - feat
          - fix
          - refactor
          - perf
          - docs
          - deps
          - chore
          - ci
          - style
          - test
          - build
"""


def _write_precommit(target_path: Path, subs: dict[str, str], *, auto_changelog: bool) -> None:
    """Write pre-commit config, optionally adding conventional-commit enforcement."""
    content = _read_template("pre-commit-config.yaml")
    content = _apply_substitutions(content, subs)
    if auto_changelog:
        # Add CHANGELOG.md exclusion to end-of-file-fixer
        content = content.replace(
            "      - id: end-of-file-fixer",
            "      - id: end-of-file-fixer\n        exclude: ^CHANGELOG\\.md$",
        )
        # Insert conventional-pre-commit block before the local hooks section
        content = content.replace(
            "\n  # Local hooks",
            _CONVENTIONAL_PRECOMMIT_BLOCK + "\n  # Local hooks",
        )
    _write_file(target_path, content)


def _write_tbump(target_path: Path, subs: dict[str, str], *, auto_changelog: bool) -> None:
    """Write tbump config, stripping changelog hooks when auto_changelog is disabled."""

    content = _read_template("tbump.toml")
    content = _apply_substitutions(content, subs)
    if not auto_changelog:
        # Remove [[before_commit]] blocks whose name contains "changelog" (case-insensitive)
        content = re.sub(
            r'\[\[before_commit\]\]\nname = "[^"]*[Cc]hangelog[^"]*"\ncmd = "[^"]*"\n\n?',
            "",
            content,
        )
        # Update the comment to reflect no changelog generation
        content = content.replace(
            "# Generate changelog, update container image tag, and regenerate cabs with the release version.",
            "# Update container image tag and regenerate cabs with the release version.",
        )
    _write_file(target_path, content)


def _read_template(name: str) -> str:
    """Read a template file from the templates directory."""
    return (TEMPLATES_DIR / name).read_text()


def _apply_substitutions(content: str, subs: dict[str, str]) -> str:
    """Replace all <PLACEHOLDER> values in content."""
    for placeholder, value in subs.items():
        content = content.replace(placeholder, value)
    return content


def _write_template(template_name: str, target_path: Path, subs: dict[str, str]) -> None:
    """Read a template, apply substitutions, and write to target."""
    content = _read_template(template_name)
    content = _apply_substitutions(content, subs)
    _write_file(target_path, content)


def _write_file(path: Path, content: str) -> None:
    """Create parent directories and write content to file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)


def _get_git_config(key: str, scope: str | None = None) -> str | None:
    """Get a git config setting, or None if it is unset.

    Args:
        key: The setting, such as user.name.
        scope: The one scope to read, --system or --global, following its includes. By default git
            reads every scope that applies where init runs.

    Returns:
        The setting's value, or None if it is unset or empty.
    """
    scope_args = [scope, "--includes"] if scope else []
    try:
        result = subprocess.run(
            ["git", "config", *scope_args, "--get", key],
            capture_output=True,
            text=True,
            check=True,
        )
        return result.stdout.strip() or None
    except subprocess.CalledProcessError:
        return None


def _check_hooks_path_unset() -> None:
    """Refuse to scaffold while core.hooksPath is set, since init could not install its git hooks.

    hip-cargo-plugins and pre-commit both refuse to install hooks while it is set, and init only
    reaches them once the scaffold is written and committed.

    Raises:
        RuntimeError: If the system or global git config sets core.hooksPath.
    """
    # A new repository sees only these two scopes, not the local config of wherever init runs.
    for scope in ("--system", "--global"):
        hooks_path = _get_git_config("core.hooksPath", scope)
        if hooks_path:
            raise RuntimeError(
                f"core.hooksPath is set to {hooks_path} in your {scope.removeprefix('--')} git config, "
                "so the new project could not have its git hooks: hip-cargo-plugins and pre-commit "
                "both refuse to install hooks while it is set. Nothing was written. Unset it and run "
                "init again. If you can't have the plugin's hooks, run "
                "`git config hip-cargo-plugins.gitHooks false` in the project afterwards, then "
                "install it again to remove them."
            )


def _git_init(branch: str, cwd: Path) -> None:
    """Initialise a git repo, falling back for old git without -b flag."""
    print(f"  Running: git init -b {branch}")
    result = subprocess.run(["git", "init", "-b", branch], cwd=cwd, capture_output=True, text=True)
    if result.returncode != 0:
        # Git < 2.28 doesn't support -b; init then rename the branch
        _run_command(["git", "init"], cwd=cwd)
        _run_command(["git", "checkout", "-b", branch], cwd=cwd)


def _run_command(cmd: list[str], cwd: Path) -> None:
    """Run a subprocess with error handling and progress output."""
    cmd_str = " ".join(cmd)
    print(f"  Running: {cmd_str}")
    try:
        subprocess.run(cmd, cwd=cwd, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as e:
        print(f"  Warning: '{cmd_str}' failed:")
        if e.stdout:
            print(f"    stdout: {e.stdout.strip()}")
        if e.stderr:
            print(f"    stderr: {e.stderr.strip()}")
        raise
