"""artworker - generate printable album posters from the iTunes store."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("artworker")
except PackageNotFoundError:  # pragma: no cover - running from a source tree without installation
    __version__ = "0.0.0"
