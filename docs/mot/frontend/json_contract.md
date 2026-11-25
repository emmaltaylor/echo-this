
# Echo This - Frontend/Backend JSON Contract

Version: 0.1
Date: November 25, 2026
Status: Proposed - Pending Person B approval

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
Maximum limit: Pending team agreement.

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

- INVALID_URL
- UNSUPPORTED_SERVICE
- SONG_NOT_FOUND
- DATA_RETRIEVAL_FAILED
- SERVER_ERROR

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

Endpoint, field names and response structure are
provisional until reviewed by Person B.
