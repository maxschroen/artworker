import io

import pytest
from PIL import Image

from artworker import cli, itunes, settings


def jpeg_bytes() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (64, 64), (200, 40, 90)).save(buffer, format="JPEG")
    return buffer.getvalue()


ALBUM = itunes.Album(
    id=7,
    name="Melodrama",
    artist="Lorde",
    artwork_url="https://example.invalid/2000x2000bb.jpg",
    track_count=2,
    copyright="℗ 2017 Lorde",
    release_date="2017-06-16T07:00:00Z",
    genre="Alternative",
    explicit=True,
)
TRACKS = [
    itunes.Track(id=1, name="Green Light", disc_number=1, number=1, time_millis=234_000),
    itunes.Track(id=2, name="Sober", disc_number=1, number=2, time_millis=197_000),
]


@pytest.fixture
def fake_store(monkeypatch):
    calls = {}

    def search_albums(term, country_code):
        calls["search"] = (term, country_code)
        return calls.get("albums", [ALBUM])

    monkeypatch.setattr(itunes, "search_albums", search_albums)
    monkeypatch.setattr(itunes, "get_album_tracks", lambda album_id, country_code: TRACKS)
    monkeypatch.setattr(itunes, "download_artwork", lambda url: jpeg_bytes())
    monkeypatch.setattr(cli.sys, "stdin", io.StringIO())  # not a terminal
    return calls


def test_one_shot_mode_generates_poster_and_remembers_country(fake_store, tmp_path, capsys):
    exit_code = cli.main(["lorde melodrama", "--country", "germany", "--output", str(tmp_path)])
    assert exit_code == 0
    assert fake_store["search"] == ("lorde melodrama", "de")
    svg = (tmp_path / "lorde-melodrama.svg").read_text(encoding="utf-8")
    assert "GREEN LIGHT" not in svg and "Green Light" in svg
    output = capsys.readouterr().out
    assert "Using first result" in output and "Poster ready" in output and "Green Light" in output
    assert settings.load()["country"] == "de"


def test_remembered_country_is_used_by_default(fake_store, tmp_path):
    settings.save(country="jp")
    assert cli.main(["x", "-o", str(tmp_path)]) == 0
    assert fake_store["search"] == ("x", "jp")


def test_no_results_exit_non_zero(fake_store, tmp_path, capsys):
    fake_store["albums"] = []
    assert cli.main(["nothing", "-o", str(tmp_path)]) == 1
    assert "No albums found" in capsys.readouterr().out


def test_interactive_mode_requires_a_terminal(fake_store, capsys):
    assert cli.main([]) == 2
    assert "No search query given" in capsys.readouterr().out


def test_invalid_arguments(capsys):
    with pytest.raises(SystemExit) as exc:
        cli.parse_args(["x", "--country", "atlantis"])
    assert exc.value.code == 2
    with pytest.raises(SystemExit):
        cli.parse_args(["x", "--scale", "0"])
