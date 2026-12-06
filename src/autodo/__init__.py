"""autodo: an LLM-backed assistant for family and business admin."""

from importlib.metadata import PackageNotFoundError, version

from autodo.core.release import from_package_version

try:
    __version__ = from_package_version(version("autodo"))
    """The one version, from ``pyproject.toml`` through the package metadata (REL-001), in its
    release form: ``1.0.0-rc.1``, not the PEP 440 ``1.0.0rc1``."""
except PackageNotFoundError:  # pragma: no cover - only when running from a bare source tree
    __version__ = "0.0.0"


def running_version() -> str:
    """The version this process runs, read at call time so a test can change it in one place."""
    return __version__
