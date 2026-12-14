def onboard():
    """Print setup instructions for CI/CD, PyPI publishing, and GitHub configuration."""
    print(
        """
================================================================================
  <PROJECT_NAME> — Setup Instructions
================================================================================

Follow these steps to complete the CI/CD and publishing setup for your project.

────────────────────────────────────────────────────────────────────────────────
  Step 1: Create a GitHub Repository
────────────────────────────────────────────────────────────────────────────────

  First, install the GitHub CLI (gh) if you haven't already:

    # macOS
    brew install gh

    # Ubuntu/Debian
    sudo apt install gh

    # Other platforms: https://github.com/cli/cli#installation

  Then authenticate:

    gh auth login

  Push your project to GitHub:

    gh repo create <GITHUB_USER>/<PROJECT_NAME> --public --source=. --push

  Or create the repo manually at https://github.com/new and push:

    git remote add origin git@github.com:<GITHUB_USER>/<PROJECT_NAME>.git
    git push -u origin <DEFAULT_BRANCH>

────────────────────────────────────────────────────────────────────────────────
  Step 2: Set Up Trusted Publishing on PyPI
────────────────────────────────────────────────────────────────────────────────

  Use PyPI's "pending trusted publisher" feature to pre-authorize GitHub
  Actions to publish your package. The PyPI project will be created
  automatically on the first successful publish.

  Go to: https://pypi.org/manage/account/publishing/

  Scroll down to "Add a new pending publisher" and fill in:
    PyPI project name: <PROJECT_NAME>
    Owner:             <GITHUB_USER>
    Repository:        <PROJECT_NAME>
    Workflow:          publish.yml
    Environment:       pypi

────────────────────────────────────────────────────────────────────────────────
  Step 3: Create GitHub Environment
────────────────────────────────────────────────────────────────────────────────

  The publish workflow requires a GitHub environment named "pypi".

  Go to: https://github.com/<GITHUB_USER>/<PROJECT_NAME>/settings/environments

  Click "New environment" and name it: pypi

────────────────────────────────────────────────────────────────────────────────
  Step 4: Set Up Branch Protection
────────────────────────────────────────────────────────────────────────────────

  Protect your default branch so all changes go through CI.

  Go to: https://github.com/<GITHUB_USER>/<PROJECT_NAME>/settings/rules

  Click "New ruleset" and configure:

    Name:              Protect <DEFAULT_BRANCH>
    Enforcement:       Active
    Target:            Default branch
    Rules to enable:
      - Require a pull request before merging
      - Require status checks to pass (add: "Code Quality", "Tests (3.11)",
        "Tests (3.14)", "Tests (3.14, arm64)", "Lightweight install (3.11)")
        and tick "Require branches to be up to date before merging": CI
        runs on pull requests only, so a PR must be tested against the
        current <DEFAULT_BRANCH>, not the one it was branched from
      - Block force pushes

  Make sure to click "Create" to save the ruleset.

────────────────────────────────────────────────────────────────────────────────
  Step 5: Make Your First Release
────────────────────────────────────────────────────────────────────────────────

  When you're ready to publish to PyPI:

    uv run tbump <INITIAL_VERSION>

  This will:
    1. Update version in pyproject.toml and __init__.py
    2. Update uv.lock (and CHANGELOG.md, if you enabled it)
    3. Commit, tag, and push
    4. GitHub Actions will build and publish to PyPI and ghcr.io

================================================================================
  That's it! Your CI/CD pipeline is fully configured.
================================================================================

────────────────────────────────────────────────────────────────────────────────
  Day-to-Day Development: The Container Image
────────────────────────────────────────────────────────────────────────────────

  Every commit names its own image, <REGISTRY>/<PROJECT_NAME>:<version>-<hash>,
  in src/<PACKAGE_NAME>/cabs/image-version.yml. hip-cargo-plugins writes that
  file when you install the project and whenever HEAD moves, and git ignores
  it. Your cabs and the container fallback both take their image from it, so
  leave the file, and the image lines in your cabs, alone.

  The publish-container workflow builds a commit's image when it is missing,
  on pushes to <DEFAULT_BRANCH> and on release tags. It moves "latest" to
  <DEFAULT_BRANCH>'s tip and adds X.Y.Z and X.Y at a release. Pull requests
  build no image. For an image of every pushed commit, change
  "branches: [<DEFAULT_BRANCH>]" to "branches: ['**']" in
  .github/workflows/publish-container.yml.

  If a run fails because the image is not found, nobody has built that
  commit's image yet. Build it in CI, which serves Stimela and every backend:

    gh workflow run publish-container.yml --ref <branch>
    gh workflow run publish-container.yml -f commit=<full commit hash>

  Or, for the CLI fallback only, build it locally from the checkout, with
  docker or podman, and run with that --backend:

    hip-cargo-plugins build-context | docker build --tag "$(hip-cargo-plugins image-reference)" -

  If the file is missing, or names another commit's image: git clean -fdX and
  git stash --all delete it, and git reset, git am and the --abort of a
  rebase, cherry-pick or revert leave it naming the image of where HEAD was.
  Write it again from the checkout with the first of these that applies (the
  container fallback's error lists them too):

    hip-cargo-plugins git-hook                    # the dev group is installed
    uv sync --reinstall-package <PROJECT_NAME>    # otherwise
    pip install --no-deps -e .                    # with pip

  For a GPU image, or extra arguments to the container runtime, set GPU and
  RUN_ARGS_* in src/<PACKAGE_NAME>/_fallback_container.py. Only the container
  fallback reads them; Stimela runs containers its own way.

────────────────────────────────────────────────────────────────────────────────

NOTE: Once you've completed the setup steps above, you can safely delete the
onboard command (cli/onboard.py and core/onboard.py) and remove it from
cli/__init__.py.

Add your own commands following the same pattern — define a CLI function
with type hints and a @stimela_cab decorator, and Stimela cab definitions
will be auto-generated from your CLI definitions via pre-commit hooks.

For more details, see: https://github.com/landmanbester/hip-cargo#readme
"""
    )
