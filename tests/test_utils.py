import pytest

from artworker.utils import compute_luminance, format_duration, millis_to_minutes_and_seconds, rgb_to_hex, slug


def test_slug():
    assert slug("Knocked Loose - A Tear in the Fabric of Life (EP)") == "knocked-loose-a-tear-in-the-fabric-of-life-ep"
    assert slug("Beyoncé – Lemonade") == "beyonce-lemonade"
    assert slug("  !!!  ") == ""


def test_durations():
    assert millis_to_minutes_and_seconds(61_999) == (1, 1)
    assert format_duration(3 * 60_000 + 7_000) == "03:07"
    assert format_duration(125 * 60_000) == "125:00"


def test_colors():
    assert rgb_to_hex([255, 0, 16]) == "#ff0010"
    assert compute_luminance([255, 255, 255]) == pytest.approx(1.0)
    assert compute_luminance([0, 0, 0]) == 0.0


def test_country_list_contains_default_store():
    from artworker.config import DEFAULT_COUNTRY_CODE
    from artworker.countries import ITUNES_STORE_COUNTRIES

    assert DEFAULT_COUNTRY_CODE in ITUNES_STORE_COUNTRIES.values()
    assert len(set(ITUNES_STORE_COUNTRIES.values())) == len(ITUNES_STORE_COUNTRIES)
