# Person A — Data and External API Handoff

Developer: Julian Gomez
Branch: julian-data-apis

## Delivered functionality

- Supported song-link validation.
- Deezer catalog metadata and available BPM.
- Last.fm related-song candidates.
- MusicBrainz producer credits.
- Verified, bounded public-playlist matching.
- Spotify metadata with ISRC-based catalog mapping.
- Apple and YouTube metadata-based identification with warnings.
- Verified collaboration performer matching.
- Caching, request throttling, and MusicBrainz failure recovery.
- Mocked provider tests and endpoint integration tests.
- Live API research and manual verification records.

## Setup

See [LIVE_API_SETUP.md](../../LIVE_API_SETUP.md).

Demo:
python -m uvicorn backend.main:app --port 8000

Live:
python -m uvicorn backend.live_main:create_live_app --factory --port 8001

Credentials belong in the private .env file.
The public .env.example contains configuration names only.

## Verification evidence

- API research: JSON smoke-test files in this directory.
- Manual verification: metadata_integration_verification.md.
- Final Python test output: final_test_run.txt.
- AI interaction summary: ../frontend/ai_interaction_log.md.
- Screenshots: evidence/ when added.

Live song identification and recommendations were verified for:
- Billie Jean through Deezer and Spotify.
- Die With A Smile through YouTube and Apple Music.

Also verified:
- Ambiguous recording rejection.
- Missing-BPM warnings.
- Metadata-identification warnings.
- Corrected album-only link guidance.

## GitHub issues

These issues were recorded retrospectively after development testing.
Fixes are on the contribution branch; merge status must be checked separately.

| Issue | Finding | Branch resolution |
|---|---|---|
| [#3](https://github.com/emmaltaylor/echo-this/issues/3) | Misleading album-link error | Preserve validator guidance |
| [#4](https://github.com/emmaltaylor/echo-this/issues/4) | Collaboration artist formats | Verify detailed performer credits |
| [#5](https://github.com/emmaltaylor/echo-this/issues/5) | Temporary producer lookup failures | Bounded retries, cooldown, shorter incomplete-data caching |
| [#6](https://github.com/emmaltaylor/echo-this/issues/6) | Missing enrichment delegation | Delegate to_song to the underlying resolver |

## Known limitations

- Apple and YouTube matching is approximate and may reject valid links.
- Missing catalog data can prevent individual match criteria.
- Playlist matching searches a bounded public-playlist sample.
- External outages and catalog changes affect live results.
- Repository-wide test totals include teammate tests.
- Passing mocked tests does not establish universal live API coverage.

## Team integration

Review and merge the contribution branch through a pull request.
Retest after resolving any merge conflicts.
Complete the team's overall acceptance-test and submission requirements.

## December 1 candidate-source update
The current live factory uses Deezer artist-track candidates instead of
Last.fm. A Last.fm key is no longer required.
See deezer_candidates_verification.md for the change, test results,
live verification, and artist-diversity limitation.
