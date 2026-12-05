"""autodo: an LLM-backed assistant for family and business admin."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("autodo")
    """The one version, from ``pyproject.toml`` through the package metadata (REL-001)."""
except PackageNotFoundError:  # pragma: no cover - only when running from a bare source tree
    __version__ = "0.0.0"


def running_version() -> str:
    """The version this process runs, read at call time so a test can change it in one place."""
    return __version__
