"""Poster rendering: template loading, text fitting, tracklist layout and SVG generation."""

import html
import json
import math
import re
from dataclasses import dataclass
from pathlib import Path

from artworker import fonts
from artworker.itunes import Album, Track
from artworker.utils import format_duration


class TemplateError(Exception):
    """Raised when a template cannot be loaded or populated."""


@dataclass
class PosterData:
    """Everything needed to render a poster."""

    album: Album
    tracks: list[Track]
    artwork_data_uri: str
    colors: list[str]


@dataclass
class TracklistItem:
    text: str
    x: float
    y: float
    text_anchor: str
    max_width: float


@dataclass
class TracklistLayout:
    font_size: float
    items: list[TracklistItem]


def load_template(path: Path) -> dict:
    """Reads a template JSON file."""
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        raise TemplateError(f"Error reading template file {path}: {e}") from e


def _number(value: float) -> str:
    """Formats a number for SVG attributes without unnecessary decimals."""
    return f"{value:.2f}".rstrip("0").rstrip(".")


def _element_attribute(element: str, attribute: str) -> str:
    match = re.search(rf'{attribute}="([^"{{}}]+)"', element)
    if not match:
        raise TemplateError(f"Template element is missing a static '{attribute}' attribute: {element}")
    return match.group(1)


def document_size(template: dict) -> tuple[int, int]:
    """Returns the (width, height) of the template's SVG document in pixels."""
    try:
        wrapper = template["svg_placeholders"]["file_wrapper_open"]
        return round(float(_element_attribute(wrapper, "width"))), round(float(_element_attribute(wrapper, "height")))
    except (KeyError, ValueError) as e:
        raise TemplateError(f"Could not determine document size: {e}") from e


def fit_text(text: str, font_file: str, font_size: float, max_width: float, max_compression: float) -> tuple[str, str]:
    """
    Fits a single line of text into max_width.

    Text that is slightly too wide is horizontally compressed via SVG textLength (down to max_compression
    of its natural width); text that would need more compression is additionally truncated with an ellipsis.

    Args:
    text (str): Unescaped text.
    font_file (str): Bundled font file name.
    font_size (float): Font size.
    max_width (float): Available width.
    max_compression (float): Smallest allowed ratio of rendered to natural width (0 < x <= 1).

    Returns:
    (text, fit_attributes) (tuple[str, str]): Possibly truncated, HTML-escaped text and the SVG attributes
    (with leading space) needed to compress it, or an empty string.
    """
    fitted = fonts.truncate_to_width(text, font_file, font_size, max_width / max_compression)
    width = fonts.text_width(fitted, font_file, font_size)
    attributes = ""
    if width > max_width:
        attributes = f' textLength="{_number(max_width)}" lengthAdjust="spacingAndGlyphs"'
    return html.escape(fitted), attributes


def layout_tracklist(titles: list[str], config: dict) -> TracklistLayout:
    """
    Distributes track titles over the template's tracklist area.

    Columns are filled top to bottom, one after another. If the titles do not fit at the default size,
    font size and line height are scaled down proportionally (to at most `min_font_size`). If they still
    do not fit, the last visible line is replaced with an overflow label such as "+ 3 MORE".

    Args:
    titles (list[str]): Track titles in order.
    config (dict): The template's "tracklist" section.

    Returns:
    layout (TracklistLayout): Font size and positioned items.
    """
    columns = config["columns"]
    first_y, last_y = config["first_baseline_y"], config["last_baseline_y"]
    span = last_y - first_y
    base_line_height, base_font_size = config["line_height"], config["font_size"]
    min_font_size = config["min_font_size"]

    def rows_for(line_height: float) -> int:
        return math.floor(span / line_height + 1e-9) + 1

    font_size, line_height = base_font_size, base_line_height
    rows = rows_for(line_height)
    rows_needed = math.ceil(len(titles) / len(columns))
    if rows_needed > rows:
        # Shrink so that exactly rows_needed lines fit into the available span (respecting min font size)
        line_height = max(span / (rows_needed - 1), base_line_height * min_font_size / base_font_size)
        font_size = base_font_size * line_height / base_line_height
        rows = rows_for(line_height)

    capacity = rows * len(columns)
    visible = list(titles)
    if len(titles) > capacity:
        hidden_count = len(titles) - (capacity - 1)
        visible = titles[: capacity - 1] + [config["overflow_label"].format(count=hidden_count)]

    column_width = (config["x_end"] - config["x_start"] - config["column_gap"] * (len(columns) - 1)) / len(columns)
    items = [
        TracklistItem(
            text=title,
            x=columns[idx // rows]["x"],
            y=first_y + (idx % rows) * line_height,
            text_anchor=columns[idx // rows]["text_anchor"],
            max_width=column_width,
        )
        for idx, title in enumerate(visible)
    ]
    return TracklistLayout(font_size=font_size, items=items)


def _rendered_text(svg_body: str) -> str:
    """Collects all text content of the generated SVG elements (used to subset the embedded fonts)."""
    return html.unescape("".join(re.findall(r"<text[^>]*>([^<]*)</text>", svg_body)))


def render_svg(template: dict, data: PosterData) -> str:
    """
    Populates a template with album data and returns the SVG document.

    Args:
    template (dict): Loaded template.
    data (PosterData): Album, tracks, artwork and palette.

    Returns:
    svg (str): Self-contained SVG document (artwork and font subsets embedded).
    """
    try:
        placeholders = template["svg_placeholders"]
        font_config = template["fonts"]
        font_files = font_config["files"]
        font_family = f"{font_config['family']}, {font_config['fallback']}"
        single_line = template["single_line_text"]
        # Elements that share horizontal space with another element ("beside": {element: neighbor})
        beside = single_line.get("beside", {})
        rendered_widths: dict[str, float] = {}

        def single_line_element(key: str, text: str) -> str:
            element = placeholders[key]
            font_size = float(_element_attribute(element, "font-size"))
            font_file = font_files[_element_attribute(element, "font-weight")]
            max_width = single_line["max_width"]
            if key in beside:
                neighbor_width = rendered_widths[beside[key]]
                max_width = max(max_width - neighbor_width - single_line["beside_gap"], single_line["beside_min_width"])
            fitted, fit = fit_text(text, font_file, font_size, max_width, single_line["max_compression"])
            rendered_widths[key] = min(fonts.text_width(html.unescape(fitted), font_file, font_size), max_width)
            return element.format(**{key: fitted, "fit": fit, "font_family": font_family})

        tracklist_config = template["tracklist"]
        tracklist_font_file = font_files[tracklist_config["font_weight"]]
        layout = layout_tracklist([track.name for track in data.tracks], tracklist_config)
        tracklist_items = []
        for item in layout.items:
            fitted, fit = fit_text(
                item.text,
                tracklist_font_file,
                layout.font_size,
                item.max_width,
                tracklist_config["max_compression"],
            )
            tracklist_items.append(
                placeholders["tracklist_item"].format(
                    x=_number(item.x),
                    y=_number(item.y),
                    text_anchor=item.text_anchor,
                    font_size=_number(layout.font_size),
                    font_weight=tracklist_config["font_weight"],
                    font_family=font_family,
                    fit=fit,
                    track_title=fitted,
                )
            )

        color_blobs = [
            placeholders["color_blob_item"].format(x=position["x"], y=position["y"], color_hex=color)
            for position, color in zip(template["color_blob_item_coordinates"], data.colors, strict=False)
        ]

        album = data.album
        body = "\n".join(
            [
                placeholders["background"],
                placeholders["album_artwork"].format(artwork_data_uri=data.artwork_data_uri),
                single_line_element("album_title", album.name.upper()),
                single_line_element("album_artist", album.artist.upper()),
                single_line_element("album_copyright", album.copyright.upper()),
                placeholders["header_separator"],
                *tracklist_items,
                placeholders["album_release_label"].format(font_family=font_family),
                placeholders["album_release_year"].format(
                    album_release_year=html.escape(album.release_year), font_family=font_family
                ),
                placeholders["album_length_label"].format(font_family=font_family),
                placeholders["album_length"].format(
                    album_length=format_duration(sum(track.time_millis for track in data.tracks)),
                    font_family=font_family,
                ),
                *color_blobs,
            ]
        )

        text = _rendered_text(body)
        font_faces = " ".join(
            fonts.font_face_css(font_config["family"], weight, file_name, text)
            for weight, file_name in font_files.items()
        )
        return "\n".join(
            [
                placeholders["file_wrapper_open"],
                placeholders["font_styles"].format(font_faces=font_faces),
                body,
                placeholders["file_wrapper_close"],
            ]
        )
    except (KeyError, IndexError, ValueError) as e:
        raise TemplateError(f"Error populating template: {type(e).__name__}: {e}") from e
