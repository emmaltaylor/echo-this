/**
 * Echo This - Frontend Application
 *
 * Handles user interactions and communication
 * between the interface and the backend.
 *
 * INC-03: Song URL submission and mock data retrieval.
 */

"use strict";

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
        message.textContent = "No recommendations found.";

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
        title.textContent = song.title;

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
 * Handles song form submission.
 */
async function handleSongSubmission(event) {
    event.preventDefault();

    const songInput = document.getElementById("song-url");
    const songUrl = songInput.value.trim();

    if (!songUrl || !isValidUrl(songUrl)) {
        alert("Please enter a valid song URL.");
        return;
    }

    console.log("Submitted URL:", songUrl);

    try {
        const data = await fetchMockResponse("success");

        console.log("Mock response:", data);
        if (data.success) {
            renderSubmittedSong(data.submitted_song);
            renderRecommendations(data.recommendations);
        }
    } catch (error) {
        console.error("Submission failed:", error);
        alert("Unable to retrieve song information.");
    }
}

/**
 * Initializes the frontend application.
 */
function initializeApp() {
    const songForm = document.getElementById("song-form");

    songForm.addEventListener("submit", handleSongSubmission);

    console.log("Echo This frontend initialized.");
}

document.addEventListener("DOMContentLoaded", initializeApp);