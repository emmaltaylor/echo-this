"""Discover catalog artist tracks without Last.fm."""

from backend.exceptions import ExternalServiceException


def _normal(value):
    return " ".join(value.split()).casefold() if isinstance(value, str) else ""


class DeezerArtistCandidates:
    """Use the candidate-client interface for artist-track discovery.

    These are candidates, not similarity claims. The recommendation
    service must still evaluate producer, BPM, and playlist matches.
    """

    def __init__(self, deezer):
        self.deezer = deezer

    def get_similar(self, title, artist, limit=20):
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 80:
            raise ValueError("limit must be an integer from 1 to 80")

        matches = self.deezer.search_tracks(title, artist, limit=5)
        artist_ids = set()

        for track in matches[:5]:
            credit = track.get("artist")
            if (
                _normal(track.get("title")) != _normal(title)
                or not isinstance(credit, dict)
                or _normal(credit.get("name")) != _normal(artist)
            ):
                continue

            identifier = str(credit.get("id", ""))
            if (
                not identifier.isascii()
                or not identifier.isdigit()
                or int(identifier) < 1
            ):
                raise ExternalServiceException("Deezer artist metadata is incomplete")

            artist_ids.add(str(int(identifier)))

        if not artist_ids:
            return []
        if len(artist_ids) != 1:
            raise ExternalServiceException("Deezer artist identity is ambiguous")

        tracks = self.deezer.get_artist_top(
            next(iter(artist_ids)), limit=limit
        )
        candidates, seen = [], set()

        for track in tracks[:limit]:
            credit = track.get("artist")
            name = track.get("title")
            if (
                not isinstance(name, str)
                or not name.strip()
                or not isinstance(credit, dict)
                or not isinstance(credit.get("name"), str)
                or not credit["name"].strip()
            ):
                continue

            pair = (_normal(name), _normal(credit["name"]))
            if pair == (_normal(title), _normal(artist)) or pair in seen:
                continue

            seen.add(pair)
            candidates.append({
                "name": name,
                "artist": {"name": credit["name"]},
            })

        return candidates
