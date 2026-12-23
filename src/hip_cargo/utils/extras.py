"""Check from package metadata that a distribution's extras are installed.

A generated wrapper runs a command natively only when it can finish natively.
Importing ``core/`` catches a missing module-scope import, but not one deferred
into a function, so the wrapper's pre-flight also reads the package metadata:
every requirement of an extra the run needs must be installed. A version the
specifier excludes only warns, since installers enforce versions and a mismatch
usually means a deliberate development setup. Nothing heavy is imported, so lazy
imports in ``core/`` stay safe.
"""

import platform
import re
import sys
import warnings
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from functools import cache
from importlib import metadata

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from packaging.version import InvalidVersion

# The extra a native run always needs. A package that does not define it (such
# as hip-cargo itself) has nothing to check.
NATIVE_EXTRA = "full"

# How many missing requirements an error names before counting the rest.
SHOWN_MISSING = 3

_EXTRA_MARKER = re.compile(r"""\bextra\s*==\s*['"]([^'"]+)['"]|['"]([^'"]+)['"]\s*==\s*extra\b""")


@dataclass
class ExtraStatus:
    """What ``dist[extra]`` lacks in this environment.

    Attributes:
        missing: ``(distribution, label)`` for each requirement that is not installed.
        mismatched: Labels of installed requirements at a version the specifier excludes.
        supported: ``False`` when the extra has requirements but none applies to this
            environment (e.g. every one is marked ``python_version >= '3.11'`` on 3.10).
        installed_any: Whether any requirement other than the package itself is installed.
    """

    missing: list[tuple[str, str]] = field(default_factory=list)
    mismatched: list[str] = field(default_factory=list)
    supported: bool = True
    installed_any: bool = False


def provided_extras(dist_name: str) -> set[str] | None:
    """The extras ``dist_name`` defines, canonicalised, or ``None`` if it is not installed."""
    try:
        dist = metadata.distribution(dist_name)
    except metadata.PackageNotFoundError:
        return None
    return {canonicalize_name(extra) for extra in dist.metadata.get_all("Provides-Extra") or []}


def check_extra(dist_name: str, extra: str) -> ExtraStatus:
    """Check every requirement of ``dist_name[extra]`` against the installed distributions.

    Requirements whose markers exclude this environment are skipped. Extras that
    a requirement names (``other[x]``, or the package's own ``pkg[x]``) are
    followed. An uninstalled ``dist_name`` has no metadata to check against, so
    nothing is reported and the import decides.
    """
    status = ExtraStatus()
    try:
        requires = metadata.requires(dist_name) or []
    except metadata.PackageNotFoundError:
        return status
    members, applicable = _requirements_of(requires, extra)
    if members and not applicable:
        status.supported = False
        return status
    seen = {(canonicalize_name(dist_name), canonicalize_name(extra))}
    # Scanning all installed packages is expensive. Do it only on the first
    # miss, and keep the result local to this check (including nested extras).
    providers = cache(metadata.packages_distributions)
    for req in applicable:
        _check_requirement(req, dist_name, status, seen, providers)
    return status


def _requirements_of(requires: list[str], extra: str) -> tuple[list[Requirement], list[Requirement]]:
    """The requirements in ``extra``, and those of them that apply to this environment."""
    own = canonicalize_name(extra)
    members: list[Requirement] = []
    applicable: list[Requirement] = []
    for line in requires:
        req = Requirement(line)
        if req.marker is None:
            continue  # a base dependency
        named = {canonicalize_name(a or b) for a, b in _EXTRA_MARKER.findall(str(req.marker))}
        if own not in named:
            continue
        members.append(req)
        # False for another platform's or Python's line, and for a line that also installs without the extra.
        if req.marker.evaluate({"extra": extra}) and not req.marker.evaluate({"extra": ""}):
            applicable.append(req)
    return members, applicable


def _installed_version(name: str, providers: Callable[[], dict[str, list[str]]]) -> tuple[str, str] | None:
    """Prefer the requested wheel, then try wheels providing its import package."""
    try:
        return name, metadata.version(name)
    except metadata.PackageNotFoundError:
        pass

    # Alternative wheels such as onnxruntime-gpu provide the same import.
    module = canonicalize_name(name).replace("-", "_")
    for provider in providers().get(module, []):
        try:
            return provider, metadata.version(provider)
        except metadata.PackageNotFoundError:
            continue
    return None


def _check_requirement(
    req: Requirement,
    root: str,
    status: ExtraStatus,
    seen: set[tuple[str, str]],
    providers: Callable[[], dict[str, list[str]]],
) -> None:
    label = req.name + (f"[{','.join(sorted(req.extras))}]" if req.extras else "") + str(req.specifier)
    match = _installed_version(req.name, providers)
    if match is None:
        status.missing.append((req.name, label))
        return
    name, installed = match
    if canonicalize_name(name) != canonicalize_name(root):
        status.installed_any = True
    if not _satisfies(req, installed):
        found = installed if name == req.name else f"{name} {installed}"
        status.mismatched.append(f"{label} (found {found})")
    for sub_extra in sorted(req.extras):
        key = (canonicalize_name(name), canonicalize_name(sub_extra))
        if key in seen:
            continue
        seen.add(key)
        try:
            requires = metadata.requires(name) or []
        except metadata.PackageNotFoundError:
            continue
        for sub_req in _requirements_of(requires, sub_extra)[1]:
            _check_requirement(sub_req, root, status, seen, providers)


def _satisfies(req: Requirement, installed: str) -> bool:
    try:
        return req.specifier.contains(installed, prereleases=True)
    except InvalidVersion:
        # A version packaging cannot parse is not worth a warning.
        return True


def require_extras(dist_name: str, extras: Iterable[str]) -> None:
    """Raise ``ImportError`` unless every requirement of each extra is installed.

    ``NATIVE_EXTRA`` is skipped when ``dist_name`` does not define it. Any other
    extra must be defined. Installed requirements at a version the specifier
    excludes are reported with a ``UserWarning``, and the run goes ahead.

    Raises:
        ImportError: An extra is not fully installed (its ``name`` is the first
            missing distribution, so the wrapper treats it as a missing
            dependency, not as a bug in the package), or none of its requirements
            applies to this environment (no ``name``).
        ValueError: An extra other than ``NATIVE_EXTRA`` is not defined by ``dist_name``.
    """
    provided = provided_extras(dist_name)
    if provided is None:
        return
    mismatched: list[str] = []
    for extra in dict.fromkeys(extras):
        if canonicalize_name(extra) not in provided:
            if extra == NATIVE_EXTRA:
                continue
            raise ValueError(f"{dist_name} does not define the extra {extra!r}")
        status = check_extra(dist_name, extra)
        if not status.supported:
            # No name: the package's own distribution name could match its import
            # package, and the wrapper would re-raise that as a bug.
            environment = f"Python {platform.python_version()}, {sys.platform} {platform.machine()}"
            raise ImportError(f"{dist_name}[{extra}] does not support this environment ({environment})")
        if status.missing:
            raise ImportError(_missing_message(dist_name, extra, status), name=status.missing[0][0])
        mismatched.extend(status.mismatched)
    if mismatched:
        warnings.warn(
            f"{dist_name} is running natively with versions its requirements exclude: {', '.join(mismatched)}",
            stacklevel=2,
        )


def _missing_message(dist_name: str, extra: str, status: ExtraStatus) -> str:
    install = f"install it with: pip install '{dist_name}[{extra}]'"
    if not status.installed_any:
        return f"{dist_name}[{extra}] is not installed; {install}"
    labels = [label for _, label in status.missing]
    shown = ", ".join(labels[:SHOWN_MISSING])
    if len(labels) > SHOWN_MISSING:
        shown += f" and {len(labels) - SHOWN_MISSING} more"
    return f"{dist_name}[{extra}] is not fully installed (missing {shown}); {install}"
