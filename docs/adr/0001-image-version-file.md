---
status: proposed
---

# Every cab takes its image from one file that hip-cargo-plugins writes

A hip-cargo package used to name its container image twice, in `CONTAINER_IMAGE` and in every cab,
kept current by a bot after each merge and by tbump at each release, so an install of an older
commit ran whatever `:latest` had become. Now every cab includes the image version file, which
hip-cargo-plugins writes at install time and whenever HEAD moves, naming the image built from that
commit's image sources, and the container fallback reads the same file. Stimela and the fallback
therefore always run the commit's own image, or fail at the pull when nobody built it. hip-cargo
owns the file's shape; the plugin writes it, and git ignores it.

The plugin is mandatory: every package that `hip-cargo init` scaffolds builds with it, and so does
hip-cargo. An opt-in would not make anything simpler, since packages that didn't opt in would still
need the constant, the literal cab images and the bot. This reverses the opt-in that #151 proposed,
so it stays proposed until Landman agrees.

## Consequences

What making the plugin mandatory gives up:

- Independence from hip-cargo-plugins. Every package needs it to build, so it must be on PyPI first.
- Packages without git hooks. Every editable install writes them; someone who can't have them has
  the plugin's opt-out, `git config hip-cargo-plugins.gitHooks false`.
- Building from plain source. A build needs a git checkout or an sdist.
- The committed model: a hand-edited branch tag, and `latest` on main. A commit whose image nobody
  built fails at the pull.
- A local `.sif` named by `CONTAINER_IMAGE`, and an image name or tag of the maintainer's choosing.
  The name is the project's and the tag is derived; only the registry is the maintainer's.
- Python 3.10, since the plugin's git hooks read TOML with the base interpreter, and `uv_build`,
  since the plugin is a hatchling build hook.

Released packages keep working: the container fallback still reads their `CONTAINER_IMAGE` until
they release versions that use the image version file.

## Considered Options

- **Opt-in, with two cab forms.** The templates and hip-cargo's own CI would carry both flows, and
  packages that stayed out would keep the bot.
- **A committed tag, as a mode beside the derived one.** It brings back the hand-edited branch tag,
  which conflicts between branches and is reverted after the merge.
- **A way for a command or package to have no image** (a `has_image` argument on `@stimela_cab`, or
  `init --image-tag-mode none`). hip-cargo templates packages that have a CLI, cabs and an image,
  and a package that doesn't want part of the template removes it.
- **A template file that the plugin fills in.** The file's shape is fixed instead, documented by
  hip-cargo and hardcoded in the plugin.
- **Keeping the bot.** It needs a GitHub App and two secrets in every package, commits to the repo
  after every merge, and still leaves older commits on a `:latest` that has moved.
- **Stamping the tag at publish time.** Only published builds would name their own image; an
  install from any other commit would not.
- **Dropping the legacy read at once.** A fresh install of a released package that pulls in the new
  hip-cargo would lose its container fallback.
