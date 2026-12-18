# hip-cargo

hip-cargo generates Stimela cab definitions from a package's Python CLI, and runs the package's
commands in its container image when they can't run natively.

## Language

### Container images

**Image reference**:
The full name of a container image, `registry/name:tag`, as docker and the container fallback take it.
_Avoid_: container URL, image URL

**Image sources**:
The files a package's container image is built from.
_Avoid_: build inputs

**Derived tag**:
The tag computed for a commit from the package version and a hash of its image sources,
`<version>-<hash>`. It names the image built from those sources.
_Avoid_: image version, per-commit tag

**Release aliases**:
The tags `:X.Y.Z` and `:X.Y`, added at a release to the image that already carries the release
commit's derived tag.
_Avoid_: release tags, version tags

**Image version file**:
The file that names the image a package's cabs and container fallback use.
_Avoid_: image tag file, version file

**Include form**:
The layout of a cab that takes its image from the image version file instead of naming it.
_Avoid_: templated cab
