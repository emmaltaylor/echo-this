"""Sample songs shared by all tests. Each candidate is built to exercise one rule.

source "Midnight Drive": 120 BPM, producer Pat Lee, in playlists with c_playlist and c_all.
"""

from backend.models import Song

SOURCE = Song("s0", "Midnight Drive", "The Echoes", bpm=120, producers=("Pat Lee",),
              external_url="https://example.test/s0")

# shares a producer only (tempo far away, never in a shared playlist)
C_PRODUCER = Song("c_producer", "Amber Lights", "Nova", bpm=140, producers=("Pat Lee",))
# producer name differs only in case/whitespace -> still a match
C_PRODUCER_CASE = Song("c_prod_case", "Blue Hour", "Nova", bpm=90, producers=("  pat   LEE ",))
# different producer
C_OTHER_PRODUCER = Song("c_other", "Cold Static", "Kite", bpm=90, producers=("Sam Roe",))

# tempo boundaries around 120 BPM
C_BPM_EXACT_PLUS = Song("c_bpm_125", "Daybreak", "Kite", bpm=125)      # +5 -> match
C_BPM_EXACT_MINUS = Song("c_bpm_115", "Evergreen", "Kite", bpm=115)    # -5 -> match
C_BPM_OVER = Song("c_bpm_126", "Fading Signal", "Kite", bpm=126)       # +6 -> no match
C_BPM_UNDER = Song("c_bpm_114", "Glasshouse", "Kite", bpm=114)         # -6 -> no match

# appears in the same playlist as the source (and nothing else matches)
C_PLAYLIST = Song("c_playlist", "Harbor Lights", "Mara", bpm=70, producers=("Zed Qu",))
# appears in playlists, but not one that contains the source
C_OTHER_PLAYLIST = Song("c_other_pl", "Ivory Tower", "Mara", bpm=70, producers=("Zed Qu",))

# matches all three rules
C_ALL = Song("c_all", "Juniper", "The Echoes", bpm=122, producers=("Pat Lee",))
# no data at all (no BPM, no producers, in no playlist)
C_NO_DATA = Song("c_nodata", "Unknown Track", "Anon")

ALL_CANDIDATES = [
    C_PRODUCER, C_PRODUCER_CASE, C_OTHER_PRODUCER,
    C_BPM_EXACT_PLUS, C_BPM_EXACT_MINUS, C_BPM_OVER, C_BPM_UNDER,
    C_PLAYLIST, C_OTHER_PLAYLIST, C_ALL, C_NO_DATA,
]

# each inner list is one playlist (song ids)
PLAYLISTS = [
    ["s0", "c_playlist", "c_all"],            # contains the source
    ["c_other_pl", "c_bpm_126", "c_other"],   # does NOT contain the source
]

URLS = {
    "https://music.example.test/track/s0": "s0",
    "https://music.example.test/track/missing": "does-not-exist",
}
