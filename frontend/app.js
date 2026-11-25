
/**
 * Echo This - Frontend Application
 *
 * Handles user interactions and communication
 * between the interface and the backend.
 *
 * INC-01: Initial frontend skeleton.
 */

"use strict";

/**
 * Initializes the frontend application.
 */
function initializeApp() {
    const songForm = document.getElementById("song-form");

    // Prevent page reload during skeleton development.
    songForm.addEventListener("submit", function (event) {
        event.preventDefault();
    });

    console.log("Echo This frontend initialized.");
}

document.addEventListener("DOMContentLoaded", initializeApp);
