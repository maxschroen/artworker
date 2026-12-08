import pytest
from PIL import Image
from rich.cells import cell_len
from rich.console import Console

from artworker import __version__, tui
from artworker.itunes import Album, Track


def album(name, artist="Artist", explicit=False):
    return Album(
        id=1,
        name=name,
        artist=artist,
        artwork_url="",
        track_count=12,
        copyright="℗ 2020",
        release_date="2020-01-01",
        genre="Pop",
        explicit=explicit,
    )


def test_banner_contains_version():
    assert __version__ in tui.banner().plain


def test_artwork_preview_uses_half_blocks():
    image = Image.new("RGB", (100, 100), "red")
    preview = tui.artwork_preview(image, 10)
    lines = preview.plain.split("\n")
    assert len(lines) == 5 and all(line == "▀" * 10 for line in lines)


def test_album_labels_are_aligned_even_with_wide_characters():
    albums = [
        album("Short"),
        album("A much much longer album name", explicit=True),
        album("日本語のアルバム", "アーティスト"),
    ]
    labels = tui.album_choice_labels(albums, 100)
    # The year column starts at the same terminal cell in every label
    positions = [cell_len(label[: label.index("2020")]) for label in labels]
    assert len(set(positions)) == 1
    assert labels[1].endswith("[E]")


def test_album_labels_truncate_on_narrow_terminals():
    labels = tui.album_choice_labels([album("X" * 200, "Y" * 200)], 60)
    assert "…" in labels[0]
    assert cell_len(labels[0]) <= 80


def test_status_prints_success_and_failure(capsys):
    with tui.status("Loading", "Loaded", "Failed"):
        pass
    with pytest.raises(RuntimeError), tui.status("Loading", "Loaded", "Failed"):
        raise RuntimeError("boom")
    output = capsys.readouterr().out
    assert output.index("Loaded") < output.index("Failed")


@pytest.mark.parametrize("width", [60, 120])
def test_album_summary_renders_at_any_width(monkeypatch, width):
    console = Console(width=width, record=True, color_system="truecolor")
    monkeypatch.setattr(tui, "console", console)
    tracks = [
        Track(id=i, name=f"Song {i}", disc_number=1 + i // 6, number=i % 6 + 1, time_millis=180_000) for i in range(12)
    ]
    console.print(
        tui.album_summary(album("Name"), tracks, Image.new("RGB", (50, 50), "blue"), ["#ffffff", "#000000"], "Germany")
    )
    text = console.export_text()
    assert "Song 11" in text and "#ffffff" in text and "Germany store" in text and "36:00" in text
    assert "2.06" in text  # multi disc numbering
    assert ("▀" in text) == (width >= 70)
