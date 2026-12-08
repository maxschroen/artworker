"""Client for the iTunes Search API."""

import re
from dataclasses import dataclass

import requests

from artworker import config


class ItunesError(Exception):
    """Raised when the iTunes API cannot be reached or returns an error."""


@dataclass
class Track:
    id: int
    name: str
    disc_number: int
    number: int
    time_millis: int


@dataclass
class Album:
    id: int
    name: str
    artist: str
    artwork_url: str
    track_count: int
    copyright: str
    release_date: str
    genre: str = ""
    explicit: bool = False

    @property
    def release_year(self) -> str:
        return self.release_date[:4]

    @property
    def label(self) -> str:
        """Human readable label used in selection prompts."""
        return f"{self.name} - {self.artist} ({self.release_year})"


def _get_json(url: str, params: dict) -> dict:
    """
    Sends a GET request with URL-encoded query parameters and returns the decoded JSON body.

    Raises:
    ItunesError: On connection errors, timeouts, non-2xx responses or invalid JSON.
    """
    try:
        response = requests.get(url, params=params, timeout=config.REQUEST_TIMEOUT_SECONDS)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        raise ItunesError(f"iTunes API request failed: {e}") from e
    except ValueError as e:
        raise ItunesError(f"iTunes API returned an invalid response: {e}") from e


def high_res_artwork_url(url: str, size: int = config.ARTWORK_SIZE_PX) -> str:
    """Rewrites an iTunes artwork thumbnail URL (e.g. .../100x100bb.jpg) to request a larger size."""
    return re.sub(r"/\d+x\d+bb\.(\w+)$", rf"/{size}x{size}bb.\1", url)


def search_albums(term: str, country_code: str) -> list[Album]:
    """
    Searches the iTunes store for albums.

    Args:
    term (str): Free text search term (artist and/or album name).
    country_code (str): ISO 3166-1 alpha-2 country code of the store front.

    Returns:
    albums (list[Album]): Matching albums, in API relevance order.
    """
    data = _get_json(
        config.SEARCH_API_BASE_URL,
        {
            "term": term.strip(),
            "entity": "album",
            "country": country_code,
            "limit": config.SEARCH_RESULT_LIMIT,
        },
    )
    albums = []
    for item in data.get("results", []):
        if item.get("wrapperType") != "collection" or item.get("collectionType") != "Album":
            continue
        artwork_url = item.get("artworkUrl100")
        if not artwork_url or "collectionId" not in item:
            continue
        albums.append(
            Album(
                id=item["collectionId"],
                name=item.get("collectionName", ""),
                artist=item.get("artistName", ""),
                artwork_url=high_res_artwork_url(artwork_url),
                track_count=item.get("trackCount", 0),
                copyright=item.get("copyright", ""),
                release_date=item.get("releaseDate", ""),
                genre=item.get("primaryGenreName", ""),
                explicit=item.get("collectionExplicitness") == "explicit",
            )
        )
    return albums


def get_album_tracks(album_id: int, country_code: str) -> list[Track]:
    """
    Looks up all tracks of an album.

    Args:
    album_id (int): iTunes collection ID.
    country_code (str): ISO 3166-1 alpha-2 country code of the store front.

    Returns:
    tracks (list[Track]): Tracks ordered by disc and track number.
    """
    data = _get_json(
        config.LOOKUP_API_BASE_URL,
        {"id": album_id, "entity": "song", "country": country_code},
    )
    tracks = [
        Track(
            id=item.get("trackId", 0),
            name=item.get("trackName", ""),
            disc_number=item.get("discNumber", 1),
            number=item.get("trackNumber", 0),
            time_millis=item.get("trackTimeMillis", 0),
        )
        for item in data.get("results", [])
        if item.get("wrapperType") == "track"
    ]
    return sorted(tracks, key=lambda track: (track.disc_number, track.number))


def download_artwork(url: str) -> bytes:
    """
    Downloads album artwork into memory.

    Raises:
    ItunesError: On connection errors, timeouts or non-2xx responses.
    """
    try:
        response = requests.get(url, timeout=config.REQUEST_TIMEOUT_SECONDS)
        response.raise_for_status()
    except requests.RequestException as e:
        raise ItunesError(f"Artwork download failed: {e}") from e
    return response.content
