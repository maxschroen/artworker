from pathlib import Path

import pytest

from artworker import export


def test_browser_override(monkeypatch, tmp_path):
    fake = tmp_path / "chrome"
    fake.write_text("")
    monkeypatch.setenv("ARTWORKER_BROWSER", str(fake))
    assert export.find_browser() == fake


def test_png_export_command(tmp_path):
    command = export.png_export_command(Path("/b/chrome"), tmp_path / "a.svg", tmp_path / "a.png", (2100, 2970), 2)
    assert "--window-size=2100,2970" in command
    assert "--force-device-scale-factor=2" in command
    assert command[-1].startswith("file://") and command[-1].endswith("a.svg")


def test_export_png_runs_browser(monkeypatch, tmp_path):
    svg = tmp_path / "poster.svg"
    svg.write_text("<svg/>")
    monkeypatch.setattr(export, "find_browser", lambda: Path("/b/chrome"))

    def run(command, **kwargs):
        assert any(part.startswith("--user-data-dir=") for part in command)
        Path(next(p for p in command if p.startswith("--screenshot=")).split("=", 1)[1]).write_bytes(b"png")

    monkeypatch.setattr(export.subprocess, "run", run)
    assert export.export_png(svg, (10, 10)) == svg.with_suffix(".png")


def test_export_png_without_browser(monkeypatch, tmp_path):
    monkeypatch.setattr(export, "find_browser", lambda: None)
    with pytest.raises(export.ExportError, match="Chrome"):
        export.export_png(tmp_path / "x.svg", (10, 10))
