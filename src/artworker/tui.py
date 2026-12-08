"""Terminal output: banner, spinners, artwork / palette previews, summary and result panels (rich based)."""

from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path

from PIL import Image
from rich import box
from rich.cells import cell_len
from rich.console import Console, Group
from rich.padding import Padding
from rich.panel import Panel
from rich.style import Style
from rich.table import Table
from rich.text import Text

from artworker import __version__
from artworker.itunes import Album, Track
from artworker.utils import format_duration

console = Console(highlight=False)

ACCENT = "#c084fc"
BANNER = r"""
  __          _                      _              ____
 / /__ _ _ __| |___      _____  _ __| | _____ _ __ / /\ \
/ // _` | '__| __\ \ /\ / / _ \| '__| |/ / _ \ '__/ /  \ \
\ \ (_| | |  | |_ \ V  V / (_) | |  |   <  __/ | / /   / /
 \_\__,_|_|   \__| \_/\_/ \___/|_|  |_|\_\___|_|/_/   /_/
""".strip("\n")
BANNER_GRADIENT = ((255, 110, 199), (168, 85, 247), (34, 211, 238))


def _interpolate(stops: tuple[tuple[int, int, int], ...], position: float) -> str:
    """Returns the hex color at position (0..1) of a multi-stop linear gradient."""
    position = min(max(position, 0.0), 1.0) * (len(stops) - 1)
    idx = min(int(position), len(stops) - 2)
    local = position - idx
    start, end = stops[idx], stops[idx + 1]
    r, g, b = (round(a + (b - a) * local) for a, b in zip(start, end, strict=True))
    return f"#{r:02x}{g:02x}{b:02x}"


def banner() -> Text:
    """The artworker logo with a horizontal color gradient."""
    lines = BANNER.splitlines()
    width = max(len(line) for line in lines)
    text = Text()
    for line in lines:
        for column, char in enumerate(line):
            text.append(char, style=f"bold {_interpolate(BANNER_GRADIENT, column / max(width - 1, 1))}")
        text.append("\n")
    text.append(f"  album poster generator · v{__version__} · by maxschroen", style="dim")
    return text


def print_banner() -> None:
    console.print(banner())
    console.print()


def success(message: str | Text) -> None:
    console.print(Text.assemble(("✔ ", "bold green"), message))


def failure(message: str | Text) -> None:
    console.print(Text.assemble(("✗ ", "bold red"), message))


def info(message: str | Text) -> None:
    console.print(Text.assemble(("• ", f"bold {ACCENT}"), message))


@contextmanager
def status(loading_text: str, success_text: str, failure_text: str) -> Generator[None, None, None]:
    """
    Shows a spinner while the wrapped block runs, then a success or failure line. Exceptions are re-raised.

    Usage:
    with status("Fetching", "Fetched", "Failed to fetch"):
        do_work()
    """
    finished_successfully = False
    try:
        with console.status(Text(f"{loading_text}…"), spinner="dots", spinner_style=ACCENT):
            yield
        finished_successfully = True
    finally:
        if finished_successfully:
            success(success_text)
        else:
            failure(failure_text)


def artwork_preview(image: Image.Image, width: int) -> Text:
    """
    Renders an image as terminal "pixel art" using upper half blocks: every character cell shows two pixels
    (foreground = upper pixel, background = lower pixel).

    Args:
    image (Image.Image): Image in any mode.
    width (int): Width in character cells (the height is width / 2 rows for square artwork).

    Returns:
    preview (Text): Renderable text block.
    """
    height_px = max(2, round(width * image.height / image.width / 2) * 2)
    pixels = image.convert("RGB").resize((width, height_px), Image.Resampling.LANCZOS).load()
    text = Text(no_wrap=True, overflow="crop")
    for y in range(0, height_px, 2):
        for x in range(width):
            top, bottom = pixels[x, y], pixels[x, y + 1]
            text.append("▀", style=Style(color=f"rgb{top}", bgcolor=f"rgb{bottom}"))
        if y < height_px - 2:
            text.append("\n")
    return text


def palette_swatches(colors: list[str]) -> Text:
    """Colored blocks with hex codes underneath, one per palette color."""
    text = Text(no_wrap=True)
    for color in colors:
        text.append("████████", style=color)
        text.append(" ")
    text.append("\n")
    for color in colors:
        text.append(f"{color:<8}", style="dim")
        text.append(" ")
    return text


def truncate_cells(text: str, width: int) -> str:
    """Truncates text to a terminal cell width (wide characters aware), adding an ellipsis if needed."""
    if cell_len(text) <= width:
        return text
    result = ""
    for char in text:
        if cell_len(result + char) > width - 1:
            break
        result += char
    return result + "…"


def pad_cells(text: str, width: int) -> str:
    """Truncates and pads text to exactly `width` terminal cells."""
    text = truncate_cells(text, width)
    return text + " " * (width - cell_len(text))


def album_choice_labels(albums: list[Album], width: int) -> list[str]:
    """
    Builds aligned, column-like labels for the album selection prompt:
    NAME  ARTIST  YEAR  TRACKS  GENRE  [E]

    Args:
    albums (list[Album]): Albums to label.
    width (int): Available terminal width for a label.

    Returns:
    labels (list[str]): One label per album.
    """
    year_width, tracks_width, explicit_width = 4, 9, 3
    genre_width = min(max((cell_len(album.genre) for album in albums), default=0), 14)
    gaps = 2 * 5
    flexible = max(width - year_width - tracks_width - explicit_width - genre_width - gaps, 20)
    name_width = min(max(cell_len(album.name) for album in albums), round(flexible * 0.6))
    artist_width = min(max(cell_len(album.artist) for album in albums), flexible - name_width)
    labels = []
    for album in albums:
        columns = [
            pad_cells(album.name, name_width),
            pad_cells(album.artist, artist_width),
            pad_cells(album.release_year, year_width),
            f"{album.track_count:>3} tracks",
            pad_cells(album.genre, genre_width),
            "[E]" if album.explicit else "   ",
        ]
        labels.append("  ".join(columns).rstrip())
    return labels


def _track_number(track: Track, multi_disc: bool) -> str:
    return f"{track.disc_number}.{track.number:02}" if multi_disc else f"{track.number:>2}"


def tracklist_table(tracks: list[Track]) -> Table:
    """Two-column tracklist with track numbers and durations."""
    multi_disc = len({track.disc_number for track in tracks}) > 1
    rows = (len(tracks) + 1) // 2
    table = Table.grid(padding=(0, 1), expand=True)
    for column in range(2):
        if column:
            table.add_column(width=2)  # gap between the two halves
        table.add_column(style="dim", justify="right", no_wrap=True)
        table.add_column(ratio=1, no_wrap=True, overflow="ellipsis")
        table.add_column(style="dim", justify="right", no_wrap=True)
    for row in range(rows):
        cells: list[str] = []
        for column, track in enumerate((tracks[row], tracks[row + rows] if row + rows < len(tracks) else None)):
            if column:
                cells.append("")
            if track is None:
                cells += ["", "", ""]
            else:
                cells += [_track_number(track, multi_disc), track.name, format_duration(track.time_millis)]
        table.add_row(*cells)
    return table


def album_summary(album: Album, tracks: list[Track], image: Image.Image, colors: list[str], store: str) -> Panel:
    """
    A card summarizing the selected album: artwork preview, metadata, color palette and tracklist.
    The artwork preview is left out on narrow terminals.
    """
    total = format_duration(sum(track.time_millis for track in tracks))
    details = Text()
    details.append(f"{album.name}\n", style="bold")
    details.append(f"{album.artist}\n\n", style=ACCENT)
    facts = [album.release_year, album.genre, f"{len(tracks)} tracks", total, f"{store} store"]
    details.append(" · ".join(fact for fact in facts if fact) + "\n", style="default")
    if album.explicit:
        details.append("Explicit\n", style="bold red")
    if album.copyright:
        details.append(f"{album.copyright}\n", style="dim italic")
    details.append("\n")
    details.append_text(palette_swatches(colors))

    art_width = 28 if console.width >= 100 else 20
    if console.width >= 70:
        header = Table.grid(padding=(0, 3))
        header.add_column(no_wrap=True)
        header.add_column()
        header.add_row(artwork_preview(image, art_width), details)
    else:
        header = details
    return Panel(
        Group(header, Padding(tracklist_table(tracks), (1, 0, 0, 0))),
        title=Text(" Album ", style=f"bold {ACCENT}"),
        title_align="left",
        border_style=ACCENT,
        box=box.ROUNDED,
        padding=(1, 2),
    )


def file_link(path: Path) -> Text:
    """A clickable (in terminals supporting OSC 8 hyperlinks) file path."""
    return Text(str(path), style=Style(color="bright_green", bold=True, link=path.resolve().as_uri()))


def result_panel(svg_path: Path, png_path: Path | None = None) -> Panel:
    lines = Text.assemble(("SVG  ", "dim"), file_link(svg_path))
    if png_path is not None:
        lines.append("\n")
        lines.append_text(Text.assemble(("PNG  ", "dim"), file_link(png_path)))
    return Panel(
        lines,
        title=Text(" Poster ready ", style="bold green"),
        title_align="left",
        border_style="green",
        box=box.ROUNDED,
        padding=(0, 2),
        expand=False,
    )
