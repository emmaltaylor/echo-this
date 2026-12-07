# Deezer Candidate Retrieval Update

Date: 2026-12-01
Branch: julian-deezer-candidates

## Reason for change
Last.fm returned HTTP 403 with error code 33, requiring the API key owner
to have Pro for the related-song method. The previous live integration
therefore failed during candidate retrieval.

## Implementation
- Replaced the live factory's Last.fm candidate client with Deezer artist tracks.
- Removed the Last.fm key requirement from live startup.
- Kept the existing producer, BPM, and verified playlist matching rules.
- Retained the historical Last.fm client and tests.
- Updated setup instructions and provider credits.

## Automated verification
Julian ran:
- Targeted tests: 26 passed.
- Full repository suite: 612 passed, 1 skipped, 1 warning.

The new tests include a mocked live request that starts without a Last.fm
key, returns a BPM-matched recommendation, and makes no Last.fm requests.

## Live verification
URL: https://www.youtube.com/watch?v=ZsEjZKNzt9E

Observed:
- Identified 7 Summers by Morgan Wallen.
- Displayed producer Joey Moi.
- Displayed unavailable BPM and metadata-identification warnings.
- Returned 14 recommendations.
- More Than My Hometown displayed Producer Match and Playlist Match tags.
- Other displayed recommendations included Cover Me Up and Don't We.

## Limitations
Candidate discovery is now artist-focused and can reduce artist diversity.
Top-track results do not themselves prove musical similarity.
External data availability still affects match coverage and results.

Earlier verification files describe the previous Last.fm-based integration.
