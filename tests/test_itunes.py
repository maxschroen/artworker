import pytest
import requests

from artworker import itunes


class FakeResponse:
    def __init__(self, payload=None, status_code=200, content=b""):
        self.payload = payload
        self.status_code = status_code
        self.content = content

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code} Error")

    def json(self):
        return self.payload


@pytest.fixture
def fake_get(monkeypatch):
    calls = []

    def install(response):
        def get(url, params=None, timeout=None):
            calls.append({"url": url, "params": params, "timeout": timeout})
            return response

        monkeypatch.setattr(itunes.requests, "get", get)
        return calls

    return install


def album_result(**overrides):
    result = {
        "wrapperType": "collection",
        "collectionType": "Album",
        "collectionId": 1,
        "collectionName": "Bridge over Troubled Water",
        "artistName": "Simon & Garfunkel",
        "artworkUrl100": "https://is1-ssl.mzstatic.com/image/thumb/a/b/c.jpg/100x100bb.jpg",
        "trackCount": 11,
        "copyright": "℗ 1970 Columbia",
        "releaseDate": "1970-01-26T08:00:00Z",
    }
    result.update(overrides)
    return result


def test_search_passes_term_as_query_parameter(fake_get):
    calls = fake_get(FakeResponse({"results": []}))
    itunes.search_albums("  Simon & Garfunkel ", "de")
    assert calls[0]["params"]["term"] == "Simon & Garfunkel"
    assert calls[0]["params"]["country"] == "de"
    assert calls[0]["timeout"] is not None


def test_search_filters_and_tolerates_missing_fields(fake_get):
    without_copyright = album_result(collectionId=2)
    del without_copyright["copyright"]
    fake_get(
        FakeResponse(
            {
                "results": [
                    album_result(),
                    without_copyright,
                    album_result(collectionId=3, collectionType="Compilation"),
                    {"wrapperType": "artist"},
                ]
            }
        )
    )
    albums = itunes.search_albums("x", "us")
    assert [album.id for album in albums] == [1, 2]
    assert albums[1].copyright == ""
    assert albums[0].artwork_url.endswith("/2000x2000bb.jpg")
    assert albums[0].label == "Bridge over Troubled Water - Simon & Garfunkel (1970)"


def test_tracks_are_sorted_by_disc_and_number(fake_get):
    fake_get(
        FakeResponse(
            {
                "results": [
                    album_result(),
                    {"wrapperType": "track", "trackId": 3, "trackName": "C", "discNumber": 2, "trackNumber": 1},
                    {
                        "wrapperType": "track",
                        "trackId": 2,
                        "trackName": "B",
                        "discNumber": 1,
                        "trackNumber": 2,
                        "trackTimeMillis": 1000,
                    },
                    {
                        "wrapperType": "track",
                        "trackId": 1,
                        "trackName": "A",
                        "discNumber": 1,
                        "trackNumber": 1,
                        "trackTimeMillis": 2000,
                    },
                ]
            }
        )
    )
    tracks = itunes.get_album_tracks(1, "us")
    assert [track.name for track in tracks] == ["A", "B", "C"]
    assert tracks[2].time_millis == 0


def test_http_errors_raise_itunes_error(fake_get):
    fake_get(FakeResponse(status_code=400))
    with pytest.raises(itunes.ItunesError):
        itunes.search_albums("x", "kp")
    with pytest.raises(itunes.ItunesError):
        itunes.download_artwork("https://example.invalid/a.jpg")


def test_high_res_artwork_url():
    assert itunes.high_res_artwork_url("https://x/y.jpg/100x100bb.jpg", 1500) == "https://x/y.jpg/1500x1500bb.jpg"
    assert itunes.high_res_artwork_url("https://x/y.png/60x60bb.png", 1500) == "https://x/y.png/1500x1500bb.png"
