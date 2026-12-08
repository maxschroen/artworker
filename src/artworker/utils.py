"""Small, dependency-free helper functions."""

import re
import unicodedata
from collections.abc import Sequence

from artworker.config import LUMINANCE_WEIGHTS


def slug(raw: str) -> str:
    """
    Converts a string to a file-name-safe slug containing only lowercase alphanumerics and hyphens.

    Args:
    raw (str): Input string to convert to slug.

    Returns:
    slug (str): Slugified string.
    """
    normalized = unicodedata.normalize("NFKD", raw).encode("ascii", "ignore").decode("ascii")
    compacted = normalized.lower().strip().replace(" ", "-")
    validated = re.sub(r"[^a-z0-9-]", "", compacted)
    return re.sub(r"-{2,}", "-", validated).strip("-")


def millis_to_minutes_and_seconds(millis: int) -> tuple[int, int]:
    """
    Converts milliseconds to a (minutes, seconds) tuple.

    Args:
    millis (int): Time in milliseconds.

    Returns:
    time_parts (tuple[int, int]): Minute and second time parts.
    """
    minutes, seconds = divmod(int(millis) // 1000, 60)
    return minutes, seconds


def format_duration(millis: int) -> str:
    """
    Formats milliseconds as MM:SS (minutes are not wrapped into hours).

    Args:
    millis (int): Time in milliseconds.

    Returns:
    duration (str): Formatted duration, e.g. "42:07".
    """
    minutes, seconds = millis_to_minutes_and_seconds(millis)
    return f"{minutes:02}:{seconds:02}"


def compute_luminance(color: Sequence[int]) -> float:
    """
    Computes the relative luminance (0..1) of an RGB color.

    Args:
    color (Sequence[int]): RGB color.

    Returns:
    luminance (float): Luminance value.
    """
    return sum(weight * channel for weight, channel in zip(LUMINANCE_WEIGHTS, color, strict=False)) / 255


def rgb_to_hex(rgb: Sequence[int]) -> str:
    """
    Converts an RGB color to a hex color string.

    Args:
    rgb (Sequence[int]): RGB color.

    Returns:
    hex_color (str): Hex color string, e.g. "#1a2b3c".
    """
    return "#{:02x}{:02x}{:02x}".format(*(int(channel) for channel in rgb[:3]))
