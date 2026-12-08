"""Interactive prompts (InquirerPy)."""

import shutil
from enum import Enum
from pathlib import Path

from InquirerPy import prompt
from InquirerPy.separator import Separator

from artworker import config, tui
from artworker.countries import COUNTRY_NAMES, ITUNES_STORE_COUNTRIES
from artworker.itunes import Album

STYLE = {
    "questionmark": f"{tui.ACCENT} bold",
    "answermark": "#22c55e bold",
    "answer": f"{tui.ACCENT}",
    "pointer": f"{tui.ACCENT} bold",
    "fuzzy_match": f"{tui.ACCENT}",
    "instruction": "#6b7280",
    "long_instruction": "#6b7280",
}


class NextAction(Enum):
    OPEN_SVG = "open_svg"
    EXPORT_PNG = "export_png"
    OPEN_PNG = "open_png"
    ANOTHER = "another"
    QUIT = "quit"


def ask(question: dict):
    """Asks a single InquirerPy question and returns the answer."""
    question = {"name": "answer", "mandatory": True, "amark": "✔", "qmark": "?", **question}
    return prompt([question], style=STYLE, style_override=False)["answer"]


def search_term() -> str:
    return ask(
        {
            "type": "input",
            "message": "Search for an artist and/or album:",
            "validate": lambda text: len(text.strip()) > 0,
            "invalid_message": "Please enter a search term.",
            "long_instruction": "e.g. “lorde melodrama” or “simon & garfunkel”",
        }
    )


def country(remembered_code: str) -> str:
    """Asks whether to use the remembered (or default) store country, otherwise offers a fuzzy country search."""
    name = COUNTRY_NAMES.get(remembered_code, remembered_code.upper())
    if ask({"type": "confirm", "message": f"Use store country {name} ({remembered_code.upper()})?", "default": True}):
        return remembered_code
    return ask(
        {
            "type": "fuzzy",
            "message": "Select a store country:",
            "choices": [{"name": name, "value": code} for name, code in ITUNES_STORE_COUNTRIES.items()],
            "long_instruction": "Type to filter · ↑↓ to move · Enter to select",
        }
    )


def album(albums: list[Album]) -> Album:
    """Album selection with aligned columns (name, artist, year, tracks, genre, explicit)."""
    width = shutil.get_terminal_size((100, 24)).columns - 4
    labels = tui.album_choice_labels(albums, width)
    # Values are indices, so albums with identical labels remain distinguishable
    idx = ask(
        {
            "type": "list",
            "message": "Select an album:",
            "choices": [{"name": label, "value": idx} for idx, label in enumerate(labels)],
            "long_instruction": "↑↓ to move · Enter to select · [E] = explicit",
            "max_height": "60%",
        }
    )
    return albums[idx]


def template() -> Path:
    if len(config.TEMPLATE_OPTIONS) == 1:
        return next(iter(config.TEMPLATE_OPTIONS.values()))
    return ask(
        {
            "type": "list",
            "message": "Select a template:",
            "choices": [{"name": name, "value": path} for name, path in config.TEMPLATE_OPTIONS.items()],
        }
    )


def next_action(png_available: bool, png_exported: bool) -> NextAction:
    """'What next?' menu shown after a poster has been generated."""
    choices = [{"name": "Open poster (SVG)", "value": NextAction.OPEN_SVG}]
    if png_exported:
        choices.append({"name": "Open PNG", "value": NextAction.OPEN_PNG})
    elif png_available:
        choices.append({"name": "Export as PNG", "value": NextAction.EXPORT_PNG})
    choices += [
        Separator(),
        {"name": "Create another poster", "value": NextAction.ANOTHER},
        {"name": "Quit", "value": NextAction.QUIT},
    ]
    return ask({"type": "list", "message": "What next?", "choices": choices})


def retry() -> bool:
    return ask({"type": "confirm", "message": "Try another search?", "default": True})
