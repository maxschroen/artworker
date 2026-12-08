from artworker import settings
from artworker.countries import resolve_country


def test_settings_roundtrip(isolated_settings):
    assert settings.load() == {}
    settings.save(country="de")
    settings.save(other=1)
    assert settings.load() == {"country": "de", "other": 1}


def test_corrupt_settings_are_ignored(isolated_settings):
    isolated_settings.mkdir(parents=True)
    (isolated_settings / settings.SETTINGS_FILE_NAME).write_text("{not json")
    assert settings.load() == {}


def test_resolve_country():
    assert resolve_country("DE") == "de"
    assert resolve_country("germany") == "de"
    assert resolve_country("united kingdom") == "gb"
    assert resolve_country("united") is None  # ambiguous
    assert resolve_country("atlantis") is None
