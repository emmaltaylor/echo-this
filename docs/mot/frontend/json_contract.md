
# Echo This - Frontend/Backend JSON Contract

Version: 1.0
Date: November 25, 2026 (approved and implemented by Nico San Esteban)
Status: Approved - implemented in backend/app.py and verified end to end

## 1. Purpose

Define the communication format between the frontend
and backend so both components can be developed
independently.

## 2. Proposed Endpoint

POST /api/recommendations

Content-Type: application/json

## 3. Request Fields

| Field | Type | Description |
|---|---|---|
| song_url | string | Submitted song URL |
| filters | array | Selected match types |
| limit | integer | Number of requested results |

Default filters: []
Default limit: 20
Maximum limit: 80 (larger values are capped at 80).

Filter values are the same words used in match_tags:
"producer", "bpm" and "playlist". Unknown values are rejected
with INVALID_FILTER. Repeated values are ignored.

## 4. Successful Response Fields

| Field | Type | Description |
|---|---|---|
| success | boolean | Request status |
| submitted_song | object | Identified song |
| recommendations | array | Recommended songs |
| warnings | array | Non-fatal retrieval warnings |

## 5. Song Fields

| Field | Type | Description |
|---|---|---|
| id | string | Unique song identifier |
| title | string | Song title |
| artist | string | Artist name |
| url | string | External song link |
| bpm | number or null | Song tempo |
| producers | array or null | Known producers |

A null value indicates unavailable information.

## 6. Recommendation Fields

Each recommendation contains a song object and
an array named match_tags.

Supported match tag values:

- producer
- bpm
- playlist

Recommendations may contain multiple match tags.

## 7. Ranking and Filtering

- Rank by number of match tags, highest first.
- Break ties alphabetically by song title.
- Multiple selected filters use AND logic.
- An empty filter array means no filtering.
- Exclude the originally submitted song.
- Apply the result limit after filtering and ranking.

The backend is responsible for recommendation logic.

## 8. Error Response

An unsuccessful response contains:

- success: false
- error.code: machine-readable error identifier
- error.message: user-friendly explanation

Supported error codes:

- INVALID_URL (blank, not a web link, or too long)
- UNSUPPORTED_SERVICE (a valid link from an unsupported service)
- SONG_NOT_FOUND
- DATA_RETRIEVAL_FAILED
- SERVER_ERROR

Additional codes added by the backend. error.message is always
user-friendly, and the frontend shows it when it has no message
of its own for the code:

- INVALID_LIMIT (limit is not a whole number from 1 to 80)
- INVALID_FILTER (unknown or malformed filter)
- INVALID_REQUEST (the request body could not be read)
- NOT_FOUND / METHOD_NOT_ALLOWED (unknown /api address)

HTTP status codes: 400 for invalid input, 404 for SONG_NOT_FOUND,
502 for DATA_RETRIEVAL_FAILED, 500 for SERVER_ERROR. The body
always has the same JSON shape whatever the status.
## 9. Empty Results

A successful response may contain an empty
recommendations array.

This is not considered a system error.

## 10. Partial Data

Unavailable information must not generate false
match tags.

Available recommendations may still be returned
alongside warning messages.

## 11. Mock Data

Sample responses are stored in frontend/mock/.

All sample songs and matching information are
fictional and intended only for testing.

## 12. Integration Status

Reviewed and approved by Person B. The backend follows this
contract exactly. Details confirmed or added during review:

- A null producers value means unavailable (never an empty array).
- A song url may be an empty string when no link is known.
- Optional extra fields in a successful response, which the
  frontend may ignore: count, message (a friendly sentence when
  recommendations is empty) and applied ({ filters, limit }).
- The frontend asks for limit 80 once, then filters and limits the
  list in the browser. The backend would also filter and limit
  itself if asked.
- Same-origin only: open the app through the backend address
  (http://127.0.0.1:8000), not by opening index.html as a file.
- ?mock=NAME on the page address (for example ?mock=partial) loads
  frontend/mock/NAME.json instead of calling the backend.
