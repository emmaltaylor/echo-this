/**
 * Echo This - Frontend Application
 *
 * Handles user interactions and communication
 * between the interface and the backend.
 *
 * INC-03: Song URL submission and mock data retrieval.
 */

"use strict";
// Stores the original, unfiltered recommendations.
let allRecommendations = [];
let isLoading = false;
/**
 * Validates a submitted song URL.
 */
function isValidUrl(value) {
    try {
        const url = new URL(value);

        return url.protocol === "https:" ||
               url.protocol === "http:";
    } catch {
        return false;
    }
}

/**
 * Retrieves a local mock response.
 */
async function fetchMockResponse(filename) {
    // Simulate network latency for mock testing.
    await new Promise(resolve => setTimeout(resolve, 2000));

    const response = await fetch(`mock/${filename}.json`);

    if (!response.ok) {
        throw new Error("Unable to retrieve mock data.");
    }

    return await response.json();
}
/**
 * Displays the identified song information.
 */
function renderSubmittedSong(song) {
    const container = document.getElementById("song-information");

    container.replaceChildren();
    container.classList.remove("placeholder");

    const title = document.createElement("strong");
    title.textContent = song.title;

    const artist = document.createElement("span");
    artist.textContent = `Artist: ${song.artist}`;

    const bpm = document.createElement("span");
    bpm.textContent = `BPM: ${song.bpm ?? "Unavailable"}`;

    const producers = document.createElement("span");
    producers.textContent = `Producer(s): ${
        song.producers?.length
            ? song.producers.join(", ")
            : "Unavailable"
    }`;

    container.append(
        title,
        document.createElement("br"),
        artist,
        document.createElement("br"),
        bpm,
        document.createElement("br"),
        producers
    );
}
/**
 * Displays recommended songs and their match tags.
 */
function renderRecommendations(recommendations) {
    const container = document.getElementById(
        "recommendation-list"
    );

    container.replaceChildren();

    if (recommendations.length === 0) {
        const message = document.createElement("p");
        message.className = "placeholder";
        message.textContent = allRecommendations.length > 0
            ? "No recommendations match your selected filters."
            : "No recommendations found.";

        container.appendChild(message);
        return;
    }

    const tagLabels = {
        producer: "Producer Match",
        bpm: "BPM Match",
        playlist: "Playlist Match"
    };

    recommendations.forEach(function (recommendation) {
        const song = recommendation.song;

        const card = document.createElement("article");
        card.className = "recommendation-card";

        const title = document.createElement("h3");

        if (song.url && isValidUrl(song.url)) {
            const link = document.createElement("a");

            link.href = song.url;
            link.textContent = song.title;
            link.target = "_blank";
            link.rel = "noopener noreferrer";
            link.className = "song-link";

            title.appendChild(link);
        } else {
            title.textContent = song.title;
        }

        const artist = document.createElement("p");
        artist.className = "recommendation-artist";
        artist.textContent = song.artist;

        const tags = document.createElement("div");
        tags.className = "match-tags";

        recommendation.match_tags.forEach(function (match) {
            if (!Object.hasOwn(tagLabels, match)) {
                return;
            }

            const tag = document.createElement("span");
            tag.className = `match-tag match-${match}`;
            tag.textContent = tagLabels[match];

            tags.appendChild(tag);
        });

        card.append(title, artist, tags);
        container.appendChild(card);
    });
}

/**
 * Returns recommendations matching all selected filters.
 */
function filterRecommendations(recommendations, selectedFilters) {
    return recommendations.filter(function (recommendation) {
        return selectedFilters.every(function (filter) {
            return recommendation.match_tags.includes(filter);
        });
    });
}
/**
 * Limits recommendations to the requested maximum.
 */
function limitRecommendations(recommendations, limit) {
    return recommendations.slice(0, limit);
}

/**
 * Displays the number of visible recommendations.
 */
function updateRecommendationCount(count) {
    const container = document.getElementById(
        "recommendation-count"
    );

    const label = count === 1
        ? "recommendation"
        : "recommendations";

    container.textContent = `Showing ${count} ${label}`;
}
/**
 * Applies the currently selected filters.
 */
function applyFilters() {
    const selectedFilters = Array.from(
        document.querySelectorAll(
            "#filter-panel input[type='checkbox']:checked"
        )
    ).map(function (checkbox) {
        return checkbox.value;
    });

    const limit = Number(
        document.getElementById("recommendation-limit").value
    );

    const filtered = filterRecommendations(
        allRecommendations,
        selectedFilters
    );

    const limited = limitRecommendations(filtered, limit);

    renderRecommendations(limited);
    updateRecommendationCount(limited.length);
}

/**
 * Clears all selected filters.
 */
function clearFilters() {
    const checkboxes = document.querySelectorAll(
        "#filter-panel input[type='checkbox']"
    );

    checkboxes.forEach(function (checkbox) {
        checkbox.checked = false;
    });

    applyFilters();
}

/**
 * Enables recommendation filter controls.
 */
function enableFilters() {
    const checkboxes = document.querySelectorAll(
        "#filter-panel input[type='checkbox']"
    );

    checkboxes.forEach(function (checkbox) {
        checkbox.disabled = false;
    });

    document.getElementById("clear-filters").disabled = false;
    document.getElementById("recommendation-limit").disabled = false;
}

function showError(message) {
    const container = document.getElementById("error-message");

    container.textContent = message;
    container.hidden = false;
}

function showWarnings(warnings) {
    const container = document.getElementById("warning-message");

    container.textContent = warnings.join(" ");
    container.hidden = warnings.length === 0;
}

function clearMessages() {
    const error = document.getElementById("error-message");
    const warning = document.getElementById("warning-message");

    error.textContent = "";
    error.hidden = true;

    warning.textContent = "";
    warning.hidden = true;
}
function setLoading(loading) {
    isLoading = loading;

    const loadingStatus = document.getElementById("loading-status");
    const submitButton = document.getElementById("submit-button");

    loadingStatus.hidden = !loading;
    submitButton.disabled = loading;

    submitButton.textContent = loading
        ? "Searching..."
        : "Discover";
}
/**
 * Handles song form submission.
 */
function resetResults() {
    allRecommendations = [];

    const songInformation = document.getElementById("song-information");

    songInformation.textContent = "Your submitted song will appear here.";
    songInformation.classList.add("placeholder");

    const recommendationList = document.getElementById("recommendation-list");

    recommendationList.replaceChildren();

    const placeholder = document.createElement("p");

    placeholder.className = "placeholder";
    placeholder.textContent = "Submit a song to discover recommendations.";

    recommendationList.appendChild(placeholder);

    document.getElementById("recommendation-count").textContent = "";

    const checkboxes = document.querySelectorAll(
        "#filter-panel input[type='checkbox']"
    );

    checkboxes.forEach(function(checkbox) {
        checkbox.checked = false;
        checkbox.disabled = true;
    });

    document.getElementById("clear-filters").disabled = true;
    document.getElementById("recommendation-limit").disabled = true;
}

function getErrorMessage(code) {
    const messages = {
        INVALID_URL: "Please enter a valid song URL.",

        UNSUPPORTED_SERVICE:
            "This music service is not currently supported.",

        SONG_NOT_FOUND:
            "We could not find this song. Please check your link and try again.",

        DATA_RETRIEVAL_FAILED:
            "Unable to retrieve music information. Please try again later.",

        SERVER_ERROR:
            "Something went wrong. Please try again later."
    };

    return Object.hasOwn(messages, code)
        ? messages[code]
        : "An unexpected error occurred. Please try again.";
}
async function handleSongSubmission(event) {
    event.preventDefault();

    if (isLoading) {
        return;
    }

    clearMessages();
    resetResults();

    const songInput = document.getElementById("song-url");
    const songUrl = songInput.value.trim();

    if (!songUrl) {
        showError("Please enter a song URL.");
        return;
    }

    if (!isValidUrl(songUrl)) {
        showError("Please enter a valid song URL.");
        return;
    }

    console.log("Submitted URL:", songUrl);

    setLoading(true);

    try {
        const data = await fetchMockResponse("success");

        console.log("Mock response:", data);

        if (!data.success) {
            showError(getErrorMessage(data.error?.code));
            return;
        }

        allRecommendations = data.recommendations;

        renderSubmittedSong(data.submitted_song);

        showWarnings(data.warnings ?? []);

        enableFilters();
        clearFilters();

    } catch (error) {
        console.error("Submission failed:", error);

        resetResults();
        clearMessages();

        showError(
            "Unable to retrieve music information. Please try again later."
        );

    } finally {
        setLoading(false);
    }
}

/**
 * Initializes the frontend application.
 */
function initializeApp() {
    const songForm = document.getElementById("song-form");

    songForm.addEventListener("submit", handleSongSubmission);

    const checkboxes = document.querySelectorAll(
        "#filter-panel input[type='checkbox']"
    );

    checkboxes.forEach(function (checkbox) {
        checkbox.addEventListener("change", applyFilters);
    });

    document.getElementById("clear-filters")
        .addEventListener("click", clearFilters);

    document.getElementById("recommendation-limit")
    .addEventListener("change", applyFilters);

    console.log("Echo This frontend initialized.");
}

document.addEventListener("DOMContentLoaded", function() {
    if (document.getElementById("song-form")) {
        initializeApp();
    }
});