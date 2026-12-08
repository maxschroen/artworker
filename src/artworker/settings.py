"""Persistent user settings (e.g. the last used store country), stored as JSON in the user config directory."""

import json
import os
import sys
from pathlib import Path

SETTINGS_FILE_NAME = "settings.json"


def config_dir() -> Path:
    """
    Returns the platform specific config directory. Can be overridden via the ARTWORKER_CONFIG_DIR env variable.
    """
    if override := os.environ.get("ARTWORKER_CONFIG_DIR"):
        return Path(override)
    if sys.platform == "win32":
        return Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming")) / "artworker"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "artworker"
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "artworker"


def load() -> dict:
    """Loads settings. Missing or corrupt settings files result in empty settings."""
    try:
        data = json.loads((config_dir() / SETTINGS_FILE_NAME).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def save(**values) -> None:
    """Merges values into the stored settings. Failures are ignored: settings are a convenience only."""
    settings = load() | values
    try:
        directory = config_dir()
        directory.mkdir(parents=True, exist_ok=True)
        (directory / SETTINGS_FILE_NAME).write_text(json.dumps(settings, indent=2), encoding="utf-8")
    except OSError:
        pass
