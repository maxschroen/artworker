"""Opening generated files and exporting PNGs via a headless Chromium-based browser."""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


class ExportError(Exception):
    """Raised when a PNG export fails."""


def _browser_candidates() -> list[Path]:
    candidates: list[Path] = []
    if override := os.environ.get("ARTWORKER_BROWSER"):
        candidates.append(Path(override))
    if sys.platform == "darwin":
        apps = [
            "Google Chrome.app/Contents/MacOS/Google Chrome",
            "Chromium.app/Contents/MacOS/Chromium",
            "Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            "Brave Browser.app/Contents/MacOS/Brave Browser",
        ]
        for root in (Path("/Applications"), Path.home() / "Applications"):
            candidates.extend(root / app for app in apps)
    elif sys.platform == "win32":
        executables = [
            r"Google\Chrome\Application\chrome.exe",
            r"Microsoft\Edge\Application\msedge.exe",
            r"BraveSoftware\Brave-Browser\Application\brave.exe",
        ]
        for variable in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
            if root := os.environ.get(variable):
                candidates.extend(Path(root) / executable for executable in executables)
    for name in (
        "google-chrome",
        "google-chrome-stable",
        "chromium",
        "chromium-browser",
        "microsoft-edge",
        "msedge",
        "brave-browser",
        "chrome",
    ):
        if found := shutil.which(name):
            candidates.append(Path(found))
    return candidates


def find_browser() -> Path | None:
    """Returns the first installed Chromium-based browser (Chrome, Chromium, Edge, Brave), if any."""
    return next((path for path in _browser_candidates() if path.is_file()), None)


def png_export_command(browser: Path, svg_path: Path, png_path: Path, size: tuple[int, int], scale: float) -> list[str]:
    """Builds the headless browser command line that screenshots the SVG at its native size times scale."""
    width, height = size
    return [
        str(browser),
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        "--no-first-run",
        "--no-default-browser-check",
        f"--force-device-scale-factor={scale:g}",
        f"--window-size={width},{height}",
        f"--screenshot={png_path.resolve()}",
        svg_path.resolve().as_uri(),
    ]


def export_png(svg_path: Path, size: tuple[int, int], scale: float = 1.0) -> Path:
    """
    Renders an SVG poster to PNG (next to the SVG) using a headless Chromium-based browser, which supports
    the embedded fonts.

    Args:
    svg_path (Path): SVG file to render.
    size (tuple[int, int]): Document size in pixels (width, height).
    scale (float): Resolution multiplier, e.g. 2 for a 4200x5940 px PNG of an A4 template.

    Returns:
    png_path (Path): Path of the generated PNG.
    """
    browser = find_browser()
    if browser is None:
        raise ExportError(
            "PNG export needs Google Chrome, Chromium, Microsoft Edge or Brave. "
            "Install one of them or point ARTWORKER_BROWSER to a Chromium-based browser executable."
        )
    png_path = svg_path.with_suffix(".png")
    png_path.unlink(missing_ok=True)
    # A throwaway profile keeps the export independent of (and invisible to) an already running browser
    with tempfile.TemporaryDirectory(prefix="artworker-browser-") as profile_dir:
        command = png_export_command(browser, svg_path, png_path, size, scale)
        command.insert(1, f"--user-data-dir={profile_dir}")
        try:
            subprocess.run(command, capture_output=True, timeout=120, check=False)
        except (OSError, subprocess.TimeoutExpired) as e:
            raise ExportError(f"PNG export failed: {e}") from e
    if not png_path.is_file():
        raise ExportError(f"PNG export failed: {browser.name} did not produce {png_path}")
    return png_path


def open_file(path: Path) -> None:
    """Opens a file with the operating system's default application."""
    if sys.platform == "win32":
        os.startfile(path)  # type: ignore[attr-defined]  # noqa: S606
    elif sys.platform == "darwin":
        subprocess.run(["open", str(path)], check=False)
    else:
        subprocess.run(["xdg-open", str(path)], check=False)
