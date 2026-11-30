"""Check from package metadata that a distribution's extras are installed.

A generated wrapper runs a command natively only when it can finish natively.
Importing ``core/`` catches a missing module-scope import, but not one deferred
into a function, so the wrapper's pre-flight also reads the package metadata:
every requirement of an extra the run needs must be installed, at a version its
specifier allows. Nothing heavy is imported, so lazy imports in ``core/`` stay
safe.
"""

from collections.abc import Iterable
from importlib import metadata

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from packaging.version import InvalidVersion

# The extra a native run always needs. A package that does not define it (such
# as hip-cargo itself) has nothing to check.
NATIVE_EXTRA = "full"


def provided_extras(dist_name: str) -> set[str] | None:
    """The extras ``dist_name`` defines, canonicalised, or ``None`` if it is not installed."""
    try:
        dist = metadata.distribution(dist_name)
    except metadata.PackageNotFoundError:
        return None
    return {canonicalize_name(extra) for extra in dist.metadata.get_all("Provides-Extra") or []}


def missing_requirements(dist_name: str, extra: str) -> list[str]:
    """Requirements of ``dist_name[extra]`` that are not installed, or are at a version it excludes.

    Requirements whose markers exclude this environment are skipped. Extras that
    a requirement names (``other[x]``, or the package's own ``pkg[x]``) are
    followed. An uninstalled ``dist_name`` gives ``[]``: there is no metadata to
    check against, so the import decides.

    Returns:
        Each unmet requirement as ``name[extras]specifier``, with the installed
        version appended when it is the version that fails.
    """
    return [label for _, label in _unmet(dist_name, extra)]


def _unmet(dist_name: str, extra: str) -> list[tuple[str, str]]:
    """``(distribution name, label)`` for each unmet requirement of ``dist_name[extra]``."""
    missing: list[tuple[str, str]] = []
    _collect_missing(dist_name, extra, missing, seen=set())
    return missing


def _collect_missing(dist_name: str, extra: str, missing: list[tuple[str, str]], seen: set[tuple[str, str]]) -> None:
    key = (canonicalize_name(dist_name), canonicalize_name(extra))
    if key in seen:
        return
    seen.add(key)
    try:
        requires = metadata.requires(dist_name) or []
    except metadata.PackageNotFoundError:
        return
    for line in requires:
        req = Requirement(line)
        # Only the extra's own requirements: base dependencies evaluate the
        # same with no extra, and markers for another platform evaluate False.
        if req.marker is None or not req.marker.evaluate({"extra": extra}) or req.marker.evaluate({"extra": ""}):
            continue
        label = req.name + (f"[{','.join(sorted(req.extras))}]" if req.extras else "") + str(req.specifier)
        try:
            installed = metadata.version(req.name)
        except metadata.PackageNotFoundError:
            missing.append((req.name, label))
            continue
        if not _satisfies(req, installed):
            missing.append((req.name, f"{label} (found {installed})"))
            continue
        for sub_extra in sorted(req.extras):
            _collect_missing(req.name, sub_extra, missing, seen)


def _satisfies(req: Requirement, installed: str) -> bool:
    try:
        return req.specifier.contains(installed, prereleases=True)
    except InvalidVersion:
        # A version packaging cannot parse is not a reason to refuse a native run.
        return True


def require_extras(dist_name: str, extras: Iterable[str]) -> None:
    """Raise ``ImportError`` unless every requirement of each extra is installed.

    ``NATIVE_EXTRA`` is skipped when ``dist_name`` does not define it. Any other
    extra must be defined.

    Raises:
        ImportError: An extra is not fully installed. Its ``name`` is the first
            missing distribution, so the wrapper treats it as a missing
            dependency, not as a bug in the package.
        ValueError: An extra other than ``NATIVE_EXTRA`` is not defined by ``dist_name``.
    """
    provided = provided_extras(dist_name)
    if provided is None:
        return
    for extra in dict.fromkeys(extras):
        if canonicalize_name(extra) not in provided:
            if extra == NATIVE_EXTRA:
                continue
            raise ValueError(f"{dist_name} does not define the extra {extra!r}")
        missing = _unmet(dist_name, extra)
        if missing:
            raise ImportError(
                f"{dist_name}[{extra}] is not fully installed (missing {', '.join(label for _, label in missing)}); "
                f"install it with: pip install '{dist_name}[{extra}]'",
                name=missing[0][0],
            )
