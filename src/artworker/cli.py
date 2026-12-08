"""Interactive command line interface."""

import sys
import threading
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path

from InquirerPy import prompt

from artworker import artwork, config, itunes, render
from artworker.countries import ITUNES_STORE_COUNTRIES
from artworker.fonts import FontError
from artworker.utils import slug

ERRORS = (itunes.ItunesError, artwork.ArtworkError, render.TemplateError, FontError, OSError)


class UserAbort(Exception):
    """Raised when the workflow cannot continue for a reason that is not a program error."""


def success(message: str) -> str:
    return f"{config.ANSI['GREEN']}✔{config.ANSI['END']} {message}"


def failure(message: str) -> str:
    return f"{config.ANSI['RED']}✗{config.ANSI['END']} {message}"


def print_title() -> None:
    """Prints the title of the script."""
    print("  __          _                      _              ____   ")
    print(" / /__ _ _ __| |___      _____  _ __| | _____ _ __ / /\\ \\  ")
    print("/ // _` | '__| __\\ \\ /\\ / / _ \\| '__| |/ / _ \\ '__/ /  \\ \\ ")
    print("\\ \\ (_| | |  | |_ \\ V  V / (_) | |  |   <  __/ | / /   / / ")
    print(" \\_\\__,_|_|   \\__| \\_/\\_/ \\___/|_|  |_|\\_\\___|_|/_/   /_/  by maxschroen")
    print("")


@contextmanager
def spinner(loading_text: str, success_text: str, failure_text: str) -> Generator[None, None, None]:
    """
    Shows a loading spinner while the wrapped block runs, then a success or failure line.

    Usage:
    with spinner("Fetching", "Fetched", "Failed to fetch"):
        do_work()
    """
    stop = threading.Event()

    def animate() -> None:
        frames = "|/-\\"
        idx = 0
        while not stop.is_set():
            print(f"  {loading_text}... {frames[idx % len(frames)]}", end="\r", flush=True)
            idx += 1
            stop.wait(0.1)

    thread = threading.Thread(target=animate, daemon=True)
    thread.start()
    finished_successfully = False
    try:
        yield
        finished_successfully = True
    finally:
        stop.set()
        thread.join()
        # Clear the spinner line before printing the result
        print("\033[2K", end="\r")
        print(success(success_text) if finished_successfully else failure(failure_text))


def ask(question: dict):
    """Asks a single InquirerPy question and returns the answer."""
    question = {"name": "answer", "mandatory": True, "amark": "✔", **question}
    return prompt([question])["answer"]


def get_user_search() -> str:
    return ask(
        {
            "type": "input",
            "message": "Search for an artist and/or album:",
            "validate": lambda text: len(text.strip()) > 0,
            "invalid_message": "Please enter a search term.",
        }
    )


def get_country_code() -> str:
    use_default = ask(
        {
            "type": "confirm",
            "message": f"Use default store country ({config.DEFAULT_COUNTRY_CODE.upper()})?",
            "default": True,
        }
    )
    if use_default:
        return config.DEFAULT_COUNTRY_CODE
    return ask(
        {
            "type": "fuzzy",
            "message": "Select a store country:",
            "choices": [{"name": name, "value": code} for name, code in ITUNES_STORE_COUNTRIES.items()],
        }
    )


def select_album(albums: list[itunes.Album]) -> itunes.Album:
    # Values are indices, so albums with identical labels remain distinguishable
    idx = ask(
        {
            "type": "list",
            "message": "Select an album:",
            "choices": [{"name": album.label, "value": idx} for idx, album in enumerate(albums)],
        }
    )
    return albums[idx]


def select_template_path() -> Path:
    if len(config.TEMPLATE_OPTIONS) == 1:
        return next(iter(config.TEMPLATE_OPTIONS.values()))
    return ask(
        {
            "type": "list",
            "message": "Select a template:",
            "choices": [{"name": name, "value": path} for name, path in config.TEMPLATE_OPTIONS.items()],
        }
    )


def run() -> Path:
    """
    Runs the interactive workflow.

    Returns:
    out_file_path (Path): Path of the generated SVG file.
    """
    print_title()
    search = get_user_search()
    country_code = get_country_code()

    with spinner(
        "Fetching albums from iTunes store",
        "Fetched albums from iTunes store",
        "Failed to fetch albums from iTunes store",
    ):
        albums = itunes.search_albums(search, country_code)
    if not albums:
        raise UserAbort("No albums found matching search criteria. Try a different search term or store country.")

    album = select_album(albums)

    with spinner(
        "Fetching tracks from iTunes store",
        "Fetched tracks from iTunes store",
        "Failed to fetch tracks from iTunes store",
    ):
        tracks = itunes.get_album_tracks(album.id, country_code)
    if not tracks:
        raise UserAbort(
            "No tracks found for the selected album. The tracks are likely not available in the selected "
            "store country, please retry with a different selection."
        )

    with spinner("Fetching album artwork", "Fetched album artwork", "Failed to fetch album artwork"):
        artwork_bytes = itunes.download_artwork(album.artwork_url)
        image = artwork.load_image(artwork_bytes)

    template = render.load_template(select_template_path())

    with spinner("Generating poster", "Generated poster", "Failed to generate poster"):
        poster = render.PosterData(
            album=album,
            tracks=tracks,
            artwork_data_uri=artwork.to_data_uri(artwork_bytes, image),
            colors=artwork.extract_palette(image),
        )
        svg = render.render_svg(template, poster)
        config.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        out_file_path = config.OUTPUT_DIR / f"{slug(f'{album.artist} - {album.name}') or album.id}.svg"
        out_file_path.write_text(svg, encoding="utf-8")
    return out_file_path


def main() -> int:
    """Entry point for the `artworker` command. Returns the process exit code."""
    try:
        out_file_path = run()
    except KeyboardInterrupt:
        print("\n  Aborted.")
        return 130
    except (UserAbort, *ERRORS) as e:
        print(failure(str(e)))
        return 1
    print(success(f"Generated SVG file {config.ANSI['LIGHT_GREEN']}{out_file_path}{config.ANSI['END']}"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
