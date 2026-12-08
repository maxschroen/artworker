import pytest


@pytest.fixture(autouse=True)
def isolated_settings(tmp_path, monkeypatch):
    """Never read or write the real user settings during tests."""
    directory = tmp_path / "config"
    monkeypatch.setenv("ARTWORKER_CONFIG_DIR", str(directory))
    return directory
