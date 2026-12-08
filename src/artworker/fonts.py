"""Bundled font handling: text measurement and SVG font embedding."""

import base64
import io
from functools import lru_cache
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from PIL import ImageFont

from artworker import config

ELLIPSIS = "…"


class FontError(Exception):
    """Raised when a font referenced by a template is not available."""


def font_path(file_name: str) -> Path:
    """Resolves a font file name to the bundled font file."""
    path = config.FONTS_DIR / file_name
    if not path.is_file():
        raise FontError(f"Font file not found: {path}")
    return path


@lru_cache(maxsize=32)
def _pil_font(file_name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(font_path(file_name)), size)


def text_width(text: str, file_name: str, size: float) -> float:
    """
    Measures the advance width of a single line of text in SVG user units (1 unit = 1 px at font-size px).

    Args:
    text (str): Unescaped text to measure.
    file_name (str): Bundled font file name.
    size (float): Font size.

    Returns:
    width (float): Text width.
    """
    # Measure at a fixed, large size and scale linearly to avoid hinting/rounding effects at small sizes
    reference_size = 1000
    return _pil_font(file_name, reference_size).getlength(text) * size / reference_size


def truncate_to_width(text: str, file_name: str, size: float, max_width: float) -> str:
    """
    Shortens text and appends an ellipsis so that it fits into max_width. Returns text unchanged if it fits.

    Args:
    text (str): Text to fit.
    file_name (str): Bundled font file name.
    size (float): Font size.
    max_width (float): Available width.

    Returns:
    text (str): Original or truncated text.
    """
    if text_width(text, file_name, size) <= max_width:
        return text
    # Binary search for the longest prefix that still fits together with the ellipsis
    low, high = 0, len(text)
    while low < high:
        mid = (low + high + 1) // 2
        if text_width(text[:mid].rstrip() + ELLIPSIS, file_name, size) <= max_width:
            low = mid
        else:
            high = mid - 1
    return text[:low].rstrip() + ELLIPSIS


def subset_font_base64(file_name: str, text: str) -> str:
    """
    Creates a TrueType subset of a bundled font containing only the glyphs needed for `text`.

    Args:
    file_name (str): Bundled font file name.
    text (str): All text that will be rendered with this font.

    Returns:
    font_b64 (str): Base64 encoded TTF data.
    """
    options = subset.Options()
    options.layout_features = ["kern", "liga", "calt", "ccmp", "locl", "mark", "mkmk"]
    options.name_IDs = ["*"]
    options.notdef_outline = True
    font = TTFont(str(font_path(file_name)))
    subsetter = subset.Subsetter(options=options)
    subsetter.populate(text=text + ELLIPSIS)
    subsetter.subset(font)
    buffer = io.BytesIO()
    font.save(buffer)
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def font_face_css(family: str, weight: str, file_name: str, text: str) -> str:
    """Builds an @font-face rule embedding a subset of a bundled font."""
    font_b64 = subset_font_base64(file_name, text)
    return (
        f"@font-face {{ font-family: '{family}'; font-weight: {weight}; font-style: normal; "
        f"src: url(data:font/ttf;base64,{font_b64}) format('truetype'); }}"
    )
