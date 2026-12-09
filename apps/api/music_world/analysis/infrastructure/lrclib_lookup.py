"""Lyrics lookup on LRCLIB (https://lrclib.net), a free community catalog of synced lyrics. One short request per song,
only artist, title and duration leave the server; the answer is validated and never logged."""

import re
from collections.abc import Sequence

import httpx
import structlog

from music_world.analysis.application.ports import FoundLyrics
from music_world.analysis.domain.lyrics import (
    MAX_DURATION_DIFF_SEC,
    MAX_STRETCH_RATIO,
    LyricLine,
    align_to_reference,
    parse_lrc,
)

log = structlog.get_logger(__name__)

BASE_URL = "https://lrclib.net"
TIMEOUT_SECONDS = 6.0
IDENTIFY_LINES = 4  # recognised lines used as the search text
IDENTIFY_MAX_CHARS = 160
IDENTIFY_MIN_MATCH = 0.5  # share of the catalog words heard in the recording to accept a song as "the same"
IDENTIFY_CANDIDATES = 8
USER_AGENT = "music-world-lyrics-lookup"  # generic: no contact details of the operator or the user


class LrclibLookup:
    def __init__(self, client: httpx.AsyncClient | None = None, base_url: str = BASE_URL) -> None:
        self._client = client
        self._base = base_url

    async def find(self, artist: str, title: str, duration_sec: float) -> FoundLyrics | None:
        params = {"artist_name": artist, "track_name": title, "duration": str(round(duration_sec))}
        try:
            if self._client is not None:
                return await self._query(self._client, params, duration_sec)
            async with httpx.AsyncClient(
                timeout=TIMEOUT_SECONDS, headers={"User-Agent": USER_AGENT}, follow_redirects=False
            ) as client:
                return await self._query(client, params, duration_sec)
        except (httpx.HTTPError, ValueError) as error:
            log.info("analysis.lyrics_lookup_failed", error=type(error).__name__)
            return None

    async def identify(self, heard: Sequence[LyricLine], duration_sec: float) -> tuple[str, str] | None:
        """Names the song from the words recognised in the voice: a catalog search by text, keeping a result whose
        length is close to the audio's and whose lyrics match what was heard. Only a few recognised words leave the
        server. None when nothing matches or the service is unreachable."""
        query = " ".join(line.text for line in heard[:IDENTIFY_LINES])[:IDENTIFY_MAX_CHARS].strip()
        if not query:
            return None
        try:
            if self._client is not None:
                return await self._search_text(self._client, query, heard, duration_sec)
            async with httpx.AsyncClient(
                timeout=TIMEOUT_SECONDS, headers={"User-Agent": USER_AGENT}, follow_redirects=False
            ) as client:
                return await self._search_text(client, query, heard, duration_sec)
        except (httpx.HTTPError, ValueError) as error:
            log.info("analysis.lyrics_identify_failed", error=type(error).__name__)
            return None

    async def _search_text(
        self, client: httpx.AsyncClient, query: str, heard: Sequence[LyricLine], duration_sec: float
    ) -> tuple[str, str] | None:
        response = await client.get(f"{self._base}/api/search", params={"q": query})
        items = response.json() if response.status_code == 200 else []
        for item in items[:IDENTIFY_CANDIDATES] if isinstance(items, list) else []:
            found = _identified(item, heard, duration_sec)
            if found is not None:
                return found
        return None

    async def _query(
        self, client: httpx.AsyncClient, params: dict[str, str], duration_sec: float
    ) -> FoundLyrics | None:
        hit = await client.get(f"{self._base}/api/get", params=params)
        if hit.status_code == 200:
            found = _read(hit.json(), duration_sec)
            if found is not None:
                return found
        elif hit.status_code != 404:
            return None
        # Not an exact match: take the best synced result of a search whose length is close to the audio's.
        search = await client.get(
            f"{self._base}/api/search",
            params={"artist_name": params["artist_name"], "track_name": params["track_name"]},
        )
        if search.status_code != 200 or not isinstance(search.json(), list):
            return None
        candidates = [found for item in search.json()[:10] if (found := _read(item, duration_sec)) is not None]
        if not candidates:
            # Fallback: catalogs often file songs under the primary artist only (strip "ft. ...", "feat. ...", "& ...").
            primary = re.split(
                r"\s*(?:ft\.?|feat\.?|featuring|&|,|\bx\b)\s*", params["artist_name"], flags=re.IGNORECASE
            )[0].strip()
            if primary and primary.casefold() != params["artist_name"].casefold():
                search_alt = await client.get(
                    f"{self._base}/api/search",
                    params={"artist_name": primary, "track_name": params["track_name"]},
                )
                if search_alt.status_code == 200 and isinstance(search_alt.json(), list):
                    items = search_alt.json()[:10]
                    candidates = [found for item in items if (found := _read(item, duration_sec)) is not None]
        # The closest length first: an exact version beats a near one whose timings have to be stretched.
        candidates.sort(key=lambda found: (found.cover, abs((found.duration or duration_sec) - duration_sec)))
        return candidates[0] if candidates else None


def _read(item: object, duration_sec: float) -> FoundLyrics | None:
    if not isinstance(item, dict):
        return None
    length = item.get("duration")
    stretch: float | None = None
    cover = False
    if isinstance(length, int | float) and abs(float(length) - duration_sec) > MAX_DURATION_DIFF_SEC:
        if duration_sec <= 0 or abs(float(length) - duration_sec) > MAX_STRETCH_RATIO * duration_sec:
            cover = True  # another recording (a cover): keep the text, the timings come from the voice itself
        else:
            stretch = float(length)
    if item.get("instrumental") is True:
        return FoundLyrics((), instrumental=True)
    synced = item.get("syncedLyrics")
    if not isinstance(synced, str) or not synced.strip():
        return None
    lines: list[LyricLine] = parse_lrc(synced)
    return FoundLyrics(tuple(lines), duration=stretch, cover=cover) if lines else None


def _identified(item: object, heard: Sequence[LyricLine], duration_sec: float) -> tuple[str, str] | None:
    if not isinstance(item, dict):
        return None
    artist, title, length = item.get("artistName"), item.get("trackName"), item.get("duration")
    synced = item.get("syncedLyrics")
    if not (isinstance(artist, str) and isinstance(title, str) and artist.strip() and title.strip()):
        return None
    if isinstance(length, int | float) and abs(float(length) - duration_sec) > max(
        MAX_DURATION_DIFF_SEC, MAX_STRETCH_RATIO * duration_sec
    ):
        return None
    reference = parse_lrc(synced) if isinstance(synced, str) else []
    aligned = align_to_reference(reference, heard) if reference else None
    if aligned is None or aligned.match < IDENTIFY_MIN_MATCH:
        return None
    return artist.strip()[:200], title.strip()[:200]
