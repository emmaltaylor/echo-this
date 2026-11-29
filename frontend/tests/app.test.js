"use strict";

let passed = 0;
let failed = 0;

function assertEqual(actual, expected) {
    if (actual !== expected) {
        throw new Error(
            `Expected ${expected}, but received ${actual}`
        );
    }
}

function assertArrayEqual(actual, expected) {
    assertEqual(
        JSON.stringify(actual),
        JSON.stringify(expected)
    );
}

function test(name, testFunction) {
    const result = document.createElement("div");

    result.className = "test-result";

    try {
        testFunction();

        passed++;

        result.classList.add("pass");
        result.textContent = `PASS: ${name}`;

    } catch (error) {
        failed++;

        result.classList.add("fail");
        result.textContent = `FAIL: ${name} - ${error.message}`;
    }

    document.getElementById("test-results").appendChild(result);
}

function addSection(name) {
    const heading = document.createElement("h2");

    heading.textContent = name;

    document.getElementById("test-results").appendChild(heading);
}

function showSummary() {
    const total = passed + failed;
    const summary = document.getElementById("summary");

    summary.textContent =
        `${passed}/${total} tests passed | ${failed} failed`;

    summary.style.color = failed === 0
        ? "#1ed760"
        : "#f87171";
}

function runTests() {

    // URL validation tests

    addSection("1. URL Validation");

    test("Accept valid HTTPS URL", function() {
        assertEqual(
            isValidUrl("https://example.com/song-001"),
            true
        );
    });

    test("Accept valid HTTP URL", function() {
        assertEqual(
            isValidUrl("http://example.com/song-001"),
            true
        );
    });

    test("Reject empty URL", function() {
        assertEqual(isValidUrl(""), false);
    });

    test("Reject invalid URL", function() {
        assertEqual(isValidUrl("hello"), false);
    });

    test("Reject FTP URL", function() {
        assertEqual(
            isValidUrl("ftp://example.com/song"),
            false
        );
    });

    test("Reject unsafe JavaScript URL", function() {
        assertEqual(
            isValidUrl("javascript:void(0)"),
            false
        );
    });

    test("Reject URL without protocol", function() {
        assertEqual(isValidUrl("example.com"), false);
    });

    // Recommendation filtering tests

addSection("2. Recommendation Filtering");

const sampleRecommendations = [
    {
        song: { title: "After Hours" },
        match_tags: ["producer", "bpm", "playlist"]
    },
    {
        song: { title: "Ocean Lights" },
        match_tags: ["producer", "bpm"]
    },
    {
        song: { title: "City Dreams" },
        match_tags: ["playlist"]
    }
];

test("No filters returns all recommendations", function() {
    assertEqual(
        filterRecommendations(sampleRecommendations, []).length,
        3
    );
});

test("Filter by producer", function() {
    assertEqual(
        filterRecommendations(sampleRecommendations, ["producer"]).length,
        2
    );
});

test("Filter by BPM", function() {
    assertEqual(
        filterRecommendations(sampleRecommendations, ["bpm"]).length,
        2
    );
});

test("Filter by playlist", function() {
    assertEqual(
        filterRecommendations(sampleRecommendations, ["playlist"]).length,
        2
    );
});

test("Multiple filters use AND logic", function() {
    const results = filterRecommendations(
        sampleRecommendations,
        ["producer", "playlist"]
    );

    assertArrayEqual(
        results.map(item => item.song.title),
        ["After Hours"]
    );
});

test("All three filters return correct song", function() {
    const results = filterRecommendations(
        sampleRecommendations,
        ["producer", "bpm", "playlist"]
    );

    assertArrayEqual(
        results.map(item => item.song.title),
        ["After Hours"]
    );
});

test("Unmatched filter returns empty array", function() {
    assertArrayEqual(
        filterRecommendations(sampleRecommendations, ["unknown"]),
        []
    );
});

test("Empty recommendations return empty array", function() {
    assertArrayEqual(
        filterRecommendations([], ["producer"]),
        []
    );
});

test("Filtering preserves original data", function() {
    const original = JSON.stringify(sampleRecommendations);

    filterRecommendations(sampleRecommendations, ["producer"]);

    assertEqual(
        JSON.stringify(sampleRecommendations),
        original
    );
});

test("Filtering preserves recommendation order", function() {
    const results = filterRecommendations(
        sampleRecommendations,
        ["playlist"]
    );

    assertArrayEqual(
        results.map(item => item.song.title),
        ["After Hours", "City Dreams"]
    );
});

// Recommendation limit tests

addSection("3. Recommendation Limits");

test("Limit recommendations to one", function() {
    assertEqual(
        limitRecommendations(sampleRecommendations, 1).length,
        1
    );
});

test("Limit recommendations to two", function() {
    assertEqual(
        limitRecommendations(sampleRecommendations, 2).length,
        2
    );
});

test("Limit larger than available recommendations", function() {
    assertEqual(
        limitRecommendations(sampleRecommendations, 20).length,
        3
    );
});

test("Zero limit returns empty array", function() {
    assertArrayEqual(
        limitRecommendations(sampleRecommendations, 0),
        []
    );
});

test("Limit empty recommendations", function() {
    assertArrayEqual(
        limitRecommendations([], 20),
        []
    );
});

test("Limiting preserves recommendation order", function() {
    const results = limitRecommendations(
        sampleRecommendations, 2
    );

    assertArrayEqual(
        results.map(item => item.song.title),
        ["After Hours", "Ocean Lights"]
    );
});

test("Limiting preserves original data", function() {
    const original = JSON.stringify(sampleRecommendations);

    limitRecommendations(sampleRecommendations, 1);

    assertEqual(
        JSON.stringify(sampleRecommendations),
        original
    );
});

test("Filter before applying recommendation limit", function() {
    const filtered = filterRecommendations(
        sampleRecommendations,
        ["playlist"]
    );

    const limited = limitRecommendations(filtered, 2);

    assertArrayEqual(
        limited.map(item => item.song.title),
        ["After Hours", "City Dreams"]
    );
});
// Error handling tests

addSection("4. Error Handling");

test("Handle invalid URL error", function() {
    assertEqual(
        getErrorMessage("INVALID_URL"),
        "Please enter a valid song URL."
    );
});

test("Handle unsupported service error", function() {
    assertEqual(
        getErrorMessage("UNSUPPORTED_SERVICE"),
        "This music service is not currently supported."
    );
});

test("Handle song not found error", function() {
    assertEqual(
        getErrorMessage("SONG_NOT_FOUND"),
        "We could not find this song. Please check your link and try again."
    );
});

test("Handle data retrieval failure", function() {
    assertEqual(
        getErrorMessage("DATA_RETRIEVAL_FAILED"),
        "Unable to retrieve music information. Please try again later."
    );
});

test("Handle server error", function() {
    assertEqual(
        getErrorMessage("SERVER_ERROR"),
        "Something went wrong. Please try again later."
    );
});

test("Handle unknown error code", function() {
    assertEqual(
        getErrorMessage("UNKNOWN_ERROR"),
        "An unexpected error occurred. Please try again."
    );
});

test("Handle missing error code", function() {
    assertEqual(
        getErrorMessage(undefined),
        "An unexpected error occurred. Please try again."
    );
});

test("Reject inherited object property as error code", function() {
    assertEqual(
        getErrorMessage("toString"),
        "An unexpected error occurred. Please try again."
    );
});

// Backend connection tests (INC-11)

addSection("5. Backend Connection");

test("Request body uses the JSON contract field names", function() {
    const body = buildRecommendationRequest("https://example.com/song");

    assertArrayEqual(Object.keys(body), ["song_url", "filters", "limit"]);
    assertEqual(body.song_url, "https://example.com/song");
});

test("Request asks for no filters and the maximum limit", function() {
    const body = buildRecommendationRequest("https://example.com/song");

    assertArrayEqual(body.filters, []);
    assertEqual(body.limit, 80);
});

test("Endpoint path matches the backend", function() {
    assertEqual(API_ENDPOINT, "/api/recommendations");
});

test("Unknown error code shows the backend's own message", function() {
    assertEqual(
        getErrorMessage(
            "INVALID_LIMIT",
            "Please choose a whole number of results between 1 and 80."
        ),
        "Please choose a whole number of results between 1 and 80."
    );
});

test("Invalid URL shows backend guidance", function() {
    assertEqual(
        getErrorMessage("INVALID_URL", "Please share the song instead of the album."),
        "Please share the song instead of the album."
    );
});

test("Unknown error code with empty message uses the default", function() {
    assertEqual(
        getErrorMessage("UNKNOWN_ERROR", ""),
        "An unexpected error occurred. Please try again."
    );
});

test("Inherited property with a backend message uses the message", function() {
    assertEqual(
        getErrorMessage("toString", "Backend text"),
        "Backend text"
    );
});
    test("Ambiguous recording shows the backend guidance", function() {
        const message = "Several recordings match this link. Please use a Spotify or Deezer song link.";
        assertEqual(getErrorMessage("SONG_NOT_FOUND", message), message);
    });

    showSummary();
}

document.addEventListener("DOMContentLoaded", runTests);