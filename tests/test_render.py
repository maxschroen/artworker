import xml.etree.ElementTree as ET

import pytest

from artworker import config, fonts, render
from artworker.itunes import Album, Track

TEMPLATE = render.load_template(config.TEMPLATE_OPTIONS["Classic"])
TRACKLIST = TEMPLATE["tracklist"]
LIGHT_FONT = TEMPLATE["fonts"]["files"][TRACKLIST["font_weight"]]
SVG_NS = "{http://www.w3.org/2000/svg}"


def make_poster(track_names, album_name="Melodrama", copyright="℗ 2017 Lorde"):
    album = Album(
        id=1,
        name=album_name,
        artist="Lorde & Friends",
        artwork_url="",
        track_count=len(track_names),
        copyright=copyright,
        release_date="2017-06-16T07:00:00Z",
    )
    tracks = [
        Track(id=i, name=name, disc_number=1, number=i, time_millis=200_000) for i, name in enumerate(track_names)
    ]
    return render.PosterData(
        album=album, tracks=tracks, artwork_data_uri="data:image/jpeg;base64,AA==", colors=["#fff"]
    )


def test_short_tracklist_uses_default_layout():
    layout = render.layout_tracklist([f"Track {i}" for i in range(10)], TRACKLIST)
    assert layout.font_size == TRACKLIST["font_size"]
    anchors = [item.text_anchor for item in layout.items]
    assert anchors == ["start"] * 8 + ["end"] * 2
    assert layout.items[0].y == TRACKLIST["first_baseline_y"]
    assert layout.items[7].y == TRACKLIST["last_baseline_y"]


def test_long_tracklist_is_scaled_down_without_dropping_tracks():
    titles = [f"Track {i}" for i in range(24)]
    layout = render.layout_tracklist(titles, TRACKLIST)
    assert [item.text for item in layout.items] == titles
    assert TRACKLIST["min_font_size"] <= layout.font_size < TRACKLIST["font_size"]
    assert max(item.y for item in layout.items) <= TRACKLIST["last_baseline_y"] + 1e-6


def test_very_long_tracklist_ends_with_overflow_label():
    titles = [f"Track {i}" for i in range(80)]
    layout = render.layout_tracklist(titles, TRACKLIST)
    assert layout.font_size == pytest.approx(TRACKLIST["min_font_size"])
    shown = len(layout.items) - 1
    assert layout.items[-1].text == TRACKLIST["overflow_label"].format(count=80 - shown)
    assert max(item.y for item in layout.items) <= TRACKLIST["last_baseline_y"] + 1e-6


def test_fit_text_compresses_slightly_long_and_truncates_very_long_text():
    size = TRACKLIST["font_size"]
    title = "A Reasonably Long Track Title (feat. Somebody)"
    natural = fonts.text_width(title, LIGHT_FONT, size)

    text, fit = render.fit_text(title, LIGHT_FONT, size, natural + 1, 0.85)
    assert (text, fit) == (title, "")

    text, fit = render.fit_text(title, LIGHT_FONT, size, natural * 0.9, 0.85)
    assert text == title and "textLength" in fit

    text, fit = render.fit_text(title, LIGHT_FONT, size, natural * 0.5, 0.85)
    assert text.endswith(fonts.ELLIPSIS)
    assert fonts.text_width(text, LIGHT_FONT, size) <= natural * 0.5 / 0.85


def test_rendered_svg_is_valid_and_self_contained():
    long_title = "An Extraordinarily Long Song Title That Would Collide With The Opposite Column For Sure"
    poster = make_poster(
        [long_title] + [f"Track <{i}> & more" for i in range(19)],
        album_name="A Very Long Album Name That Will Not Fit Into A Single Line Without Compression",
    )
    svg = render.render_svg(TEMPLATE, poster)

    root = ET.fromstring(svg)  # raises on invalid XML (e.g. unescaped "&" or "<")
    texts = [element.text for element in root.iter(f"{SVG_NS}text")]
    assert "Track <0> & more" in texts
    assert "LORDE & FRIENDS" in texts
    assert "66:40" in texts  # 20 tracks * 200 s
    assert "@font-face" in svg and "data:font/ttf;base64," in svg

    title = next(e for e in root.iter(f"{SVG_NS}text") if e.text and e.text.startswith("A VERY LONG"))
    assert title.get("lengthAdjust") == "spacingAndGlyphs"
    track = next(e for e in root.iter(f"{SVG_NS}text") if e.text and e.text.startswith("An Extra"))
    assert track.text.endswith(fonts.ELLIPSIS)


def test_broken_template_raises_template_error():
    broken = {**TEMPLATE, "svg_placeholders": {}}
    with pytest.raises(render.TemplateError):
        render.render_svg(broken, make_poster(["A"]))


def test_copyright_does_not_run_under_the_artist_name():
    poster = make_poster(["A"], copyright="℗ Originally released 1970. All rights reserved by a very long label name")
    root = ET.fromstring(render.render_svg(TEMPLATE, poster))
    texts = {element.text: element for element in root.iter(f"{SVG_NS}text")}
    single_line = TEMPLATE["single_line_text"]
    artist_width = fonts.text_width("LORDE & FRIENDS", "InterDisplay-ExtraLight.ttf", 52)
    allowed = single_line["max_width"] - artist_width - single_line["beside_gap"]
    copyright_element = next(e for text, e in texts.items() if text and text.startswith("℗"))
    length = copyright_element.get("textLength")
    width = float(length) if length else fonts.text_width(copyright_element.text, "InterDisplay-Bold.ttf", 28)
    assert width <= allowed + 0.01
