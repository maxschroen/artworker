"""Command line interface: argument parsing, the poster workflow and the interactive session loop."""

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

from rich.text import Text

from artworker import __version__, artwork, config, export, itunes, prompts, render, settings, tui
from artworker.countries import COUNTRY_NAMES, resolve_country
from artworker.fonts import FontError
from artworker.utils import slug

ERRORS = (
    itunes.ItunesError,
    artwork.ArtworkError,
    render.TemplateError,
    FontError,
    export.ExportError,
    OSError,
)


class UserAbort(Exception):
    """Raised when the workflow cannot continue for a reason that is not a program error."""


@dataclass
class Poster:
    svg_path: Path
    document_size: tuple[int, int]
    png_path: Path | None = None


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="artworker",
        description="Generate printable album posters from the iTunes store. "
        "Run without arguments for the interactive mode.",
    )
    parser.add_argument("query", nargs="?", help="artist and/or album to search for (skips the search prompt)")
    parser.add_argument("-c", "--country", help="store country code or name, e.g. 'de' or 'germany'")
    parser.add_argument(
        "-f",
        "--first",
        action="store_true",
        help="use the first search result without asking (implied without a terminal)",
    )
    parser.add_argument("-t", "--template", choices=list(config.TEMPLATE_OPTIONS), help="poster template")
    parser.add_argument("-o", "--output", type=Path, default=config.OUTPUT_DIR, help="output directory (default: out)")
    parser.add_argument("--png", action="store_true", help="also export a PNG (needs Chrome, Chromium, Edge or Brave)")
    parser.add_argument(
        "--scale", type=float, default=1.0, help="PNG resolution multiplier, e.g. 2 for 4200x5940 px (default: 1)"
    )
    parser.add_argument("--open", action="store_true", help="open the result when done")
    parser.add_argument("--no-preview", action="store_true", help="do not show the album summary card")
    parser.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)
    if args.country is not None:
        code = resolve_country(args.country)
        if code is None:
            parser.error(f"unknown or ambiguous store country: {args.country!r}")
        args.country = code
    if args.scale <= 0:
        parser.error("--scale must be positive")
    return args


def remembered_country() -> str:
    code = settings.load().get("country", config.DEFAULT_COUNTRY_CODE)
    return code if code in COUNTRY_NAMES else config.DEFAULT_COUNTRY_CODE


def create_poster(args: argparse.Namespace, query: str, country_code: str) -> Poster:
    """
    Searches, lets the user pick an album (unless --first), shows the summary card and writes the SVG.

    Returns:
    poster (Poster): Paths and size of the generated poster.
    """
    with tui.status(
        f"Searching {COUNTRY_NAMES.get(country_code, country_code.upper())} store for “{query}”",
        "Fetched albums",
        "Failed to fetch albums",
    ):
        albums = itunes.search_albums(query, country_code)
    if not albums:
        raise UserAbort("No albums found matching search criteria. Try a different search term or store country.")

    album = albums[0] if args.first else prompts.album(albums)
    if args.first:
        tui.info(Text.assemble("Using first result: ", (album.label, "bold")))

    with tui.status("Fetching tracks and artwork", "Fetched tracks and artwork", "Failed to fetch album details"):
        tracks = itunes.get_album_tracks(album.id, country_code)
        if not tracks:
            raise UserAbort(
                "No tracks found for the selected album. The tracks are likely not available in the selected "
                "store country, please retry with a different selection."
            )
        artwork_bytes = itunes.download_artwork(album.artwork_url)
        image = artwork.load_image(artwork_bytes)
        colors = artwork.extract_palette(image)

    if not args.no_preview:
        tui.console.print(
            tui.album_summary(album, tracks, image, colors, COUNTRY_NAMES.get(country_code, country_code.upper()))
        )

    template_path = config.TEMPLATE_OPTIONS[args.template] if args.template else prompts.template()
    template = render.load_template(template_path)

    with tui.status("Rendering poster", "Rendered poster", "Failed to render poster"):
        svg = render.render_svg(
            template,
            render.PosterData(
                album=album,
                tracks=tracks,
                artwork_data_uri=artwork.to_data_uri(artwork_bytes, image),
                colors=colors,
            ),
        )
        args.output.mkdir(parents=True, exist_ok=True)
        svg_path = args.output / f"{slug(f'{album.artist} - {album.name}') or album.id}.svg"
        svg_path.write_text(svg, encoding="utf-8")
    settings.save(country=country_code)
    return Poster(svg_path=svg_path, document_size=render.document_size(template))


def export_png(poster: Poster, scale: float) -> None:
    width, height = poster.document_size
    with tui.status(
        f"Exporting PNG ({round(width * scale)}×{round(height * scale)} px)", "Exported PNG", "PNG export failed"
    ):
        poster.png_path = export.export_png(poster.svg_path, poster.document_size, scale)


def finish(poster: Poster, args: argparse.Namespace) -> None:
    """Applies --png / --open and prints the result panel."""
    if args.png:
        export_png(poster, args.scale)
    tui.console.print(tui.result_panel(poster.svg_path, poster.png_path))
    if args.open:
        export.open_file(poster.png_path or poster.svg_path)


def next_steps(poster: Poster, args: argparse.Namespace) -> bool:
    """
    Runs the 'What next?' menu until the user creates another poster or quits.

    Returns:
    another (bool): True if the user wants to create another poster.
    """
    png_available = export.find_browser() is not None
    while True:
        action = prompts.next_action(png_available, poster.png_path is not None)
        if action is prompts.NextAction.OPEN_SVG:
            export.open_file(poster.svg_path)
        elif action is prompts.NextAction.OPEN_PNG and poster.png_path:
            export.open_file(poster.png_path)
        elif action is prompts.NextAction.EXPORT_PNG:
            try:
                export_png(poster, args.scale)
                tui.success(Text.assemble("Saved ", tui.file_link(poster.png_path)))
            except export.ExportError as e:
                tui.failure(str(e))
                png_available = False
        elif action is prompts.NextAction.ANOTHER:
            tui.console.print()
            return True
        else:
            return False


def run_once(args: argparse.Namespace) -> int:
    """Non-interactive-ish mode: query given on the command line, one poster, no menus."""
    country_code = args.country or remembered_country()
    # Without a terminal there is nobody to answer the album prompt
    args.first = args.first or not sys.stdin.isatty()
    try:
        poster = create_poster(args, args.query, country_code)
        finish(poster, args)
    except (UserAbort, *ERRORS) as e:
        tui.failure(str(e))
        return 1
    return 0


def run_interactive(args: argparse.Namespace) -> int:
    """Interactive session: prompts for everything and loops until the user quits."""
    tui.print_banner()
    exit_code = 0
    while True:
        query = prompts.search_term()
        country_code = args.country or prompts.country(remembered_country())
        try:
            poster = create_poster(args, query, country_code)
            finish(poster, args)
            exit_code = 0
        except (UserAbort, *ERRORS) as e:
            tui.failure(str(e))
            exit_code = 1
            if prompts.retry():
                tui.console.print()
                continue
            return exit_code
        if not next_steps(poster, args):
            return exit_code


def main(argv: list[str] | None = None) -> int:
    """Entry point for the `artworker` command. Returns the process exit code."""
    args = parse_args(argv)
    try:
        if args.query:
            return run_once(args)
        if not sys.stdin.isatty():
            tui.failure("No search query given. Pass one as argument when not running in an interactive terminal.")
            return 2
        return run_interactive(args)
    except KeyboardInterrupt:
        tui.console.print("\n[dim]Aborted.[/dim]")
        return 130


if __name__ == "__main__":
    sys.exit(main())
