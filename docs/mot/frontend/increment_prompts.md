# Echo This - Increment Prompts

## INC-01: Frontend Skeleton and Page Layout

Date: November 25, 2026

### Implementation Prompt

Using prompt_0.md as the master context, create the
initial frontend skeleton for Echo This using HTML,
CSS and JavaScript.

The page must include:
- Application name and description.
- Song URL input field.
- Submit button.
- Submitted song information section.
- Recommendation results section.
- Filter controls section.
- Footer for future API attribution.

Use separate HTML, CSS and JavaScript files to support
separation of concerns and maintainability.

The interface should be responsive, readable and easy
to navigate.

Do not implement backend communication, recommendation
algorithms or external API calls in this increment.

### Dependencies

None.

### Related Requirements

FR-1, FR-2, NFR 6.4, NFR 6.6.

### Verification Protocol

| Test ID | Test Case | Expected Result |
|---|---|---|
| T01-01 | Open the webpage | Page loads successfully |
| T01-02 | Inspect page heading | Echo This title is visible |
| T01-03 | Inspect input controls | URL input and Submit button are visible |
| T01-04 | Inspect page sections | Song, results, filters and footer sections exist |
| T01-05 | Resize browser window | Layout remains usable |
| T01-06 | Inspect browser console | No JavaScript errors |

### Acceptance Criteria

All six tests must pass before proceeding to INC-02.

## INC-02: JSON Contract and Mock Responses

Date: November 25, 2026
Critical Checkpoint: Yes

### Implementation Prompt

Using prompt_0.md as the master context, define a
provisional JSON contract between the frontend and backend.

The contract must support:

- Submitted song URL.
- Identified song information.
- Recommended song title and artist.
- Producer, BPM and Playlist match tags.
- Multiple match tags per recommendation.
- External song links.
- Selected filters.
- Adjustable recommendation count.
- Warnings for unavailable information.
- User-friendly error messages.
- Empty recommendation results.

Create sample JSON files containing fictional song data
for independent frontend development and testing.

Keep the mock data separate from the user interface.
Do not implement real API calls or recommendation
algorithms in this increment.

The contract must remain provisional until approved
by Person B.

### Dependencies

INC-01: Completed and verified.

### Related Requirements

FR-4 through FR-15, FR-20 through FR-23.

### Verification Protocol

| Test ID | Test Case | Expected Result |
|---|---|---|
| T02-01 | Parse sample JSON files | All files contain valid JSON |
| T02-02 | Inspect submitted song | Required song fields exist |
| T02-03 | Inspect recommendations | Titles, artists, links and match tags exist |
| T02-04 | Inspect multiple match tags | Multiple tags are supported |
| T02-05 | Inspect error responses | Error codes and messages exist |
| T02-06 | Inspect empty response | Empty recommendation array is supported |
| T02-07 | Inspect partial data response | Warnings and available results coexist |
| T02-08 | Regression test INC-01 | Existing frontend remains functional |

### Acceptance Criteria

All eight tests must pass.

Team approval of the JSON contract remains pending
until coordination with Person B.

### Critical Checkpoint Protocol

Risk: Incompatible frontend and backend data structures.

Isolation: Validate JSON files independently of the UI.

Mitigation: Document and share the proposed contract
with Person B.

Rollback: Restore the last verified frontend commit.

## INC-03: Song URL Submission

### Objective
Implement functional song URL submission using
local mock JSON responses.

### Requirements
- Capture the URL entered by the user.
- Handle Discover button submission.
- Prevent default form submission behavior.
- Validate that the input is a valid URL.
- Retrieve the appropriate mock JSON response.
- Handle empty or invalid input.
- Preserve the existing frontend layout.

### Constraints
- Use vanilla JavaScript.
- Do not require a working backend.
- Follow the proposed JSON contract.
- Keep submission logic separate from presentation.
- Do not expose API credentials.

### Verification Tests
- T03-01: Valid URL submission works.
- T03-02: Empty input is rejected.
- T03-03: Invalid URL is rejected.
- T03-04: Mock JSON response loads successfully.
- T03-05: Submission does not reload the page.
- T03-06: No unexpected console errors.
- T03-07: Previous functionality remains intact.

### Acceptance Criteria
All seven verification tests must pass before
proceeding to INC-04.

## INC-04: Display Submitted Song Information

### Objective
Display identified song information using the
submitted_song object from the JSON response.

### Requirements
- Display song title and artist.
- Display BPM and producer information.
- Handle missing metadata gracefully.
- Replace placeholder content after submission.
- Replace previous results on repeated submissions.

### Constraints
- Use vanilla JavaScript.
- Keep rendering logic in a separate function.
- Follow the proposed JSON contract.
- Preserve existing submission functionality.
- Use safe DOM manipulation.

### Verification Tests
- T04-01: Song title displays correctly.
- T04-02: Artist displays correctly.
- T04-03: BPM displays correctly.
- T04-04: Producer information displays correctly.
- T04-05: Missing metadata is handled gracefully.
- T04-06: Repeated submissions do not duplicate content.
- T04-07: Previous functionality remains intact.

### Acceptance Criteria
All seven verification tests must pass before
proceeding to INC-05.

## INC-05: Display Recommendations and Match Tags

### Objective
Dynamically display recommended songs and their
associated match tags using the JSON response.

### Requirements
- Display each recommended song's title and artist.
- Display all associated match tags.
- Visually distinguish each match type.
- Preserve the recommendation order from the backend.
- Prevent duplicate results on repeated submissions.
- Handle an empty recommendations array.

### Constraints
- Use vanilla JavaScript and CSS.
- Keep recommendation rendering in a separate function.
- Use safe DOM manipulation.
- Follow the proposed JSON contract.
- Do not generate unsupported match tags.
- Preserve existing functionality.

### Verification Tests
- T05-01: All three mock recommendations display.
- T05-02: Song titles and artists are correct.
- T05-03: Match tags correspond to the JSON data.
- T05-04: Match types are visually distinguishable.
- T05-05: Recommendation order is preserved.
- T05-06: Repeated submissions do not duplicate results.
- T05-07: Empty recommendations are handled gracefully.
- T05-08: Partial data displays only supported match tags.
- T05-09: Previous functionality remains intact.

### Acceptance Criteria
All nine verification tests must pass before
proceeding to INC-06.

## INC-06: Functional Recommendation Filters

### Objective
Allow users to filter recommendations by producer,
BPM, and playlist match types.

### Requirements
- Enable filters after successful song submission.
- Support individual match-type filtering.
- Support multiple filters using AND logic.
- Update recommendations when filters change.
- Restore all recommendations using Clear All.
- Preserve the original recommendation order.
- Handle filters that produce no results.
- Reset filters when a new song is submitted.

### Constraints
- Use vanilla JavaScript.
- Keep filtering logic separate from rendering.
- Preserve the original recommendation data.
- Do not modify the original match tags.
- Preserve existing functionality.

### Verification Tests
- T06-01: Filters enable after successful submission.
- T06-02: Producer filter works correctly.
- T06-03: BPM filter works correctly.
- T06-04: Playlist filter works correctly.
- T06-05: Multiple filters use AND logic.
- T06-06: All three filters work together.
- T06-07: Clear All restores recommendations.
- T06-08: No matching results are handled gracefully.
- T06-09: New submissions reset filters.
- T06-10: Previous functionality remains intact.

### Acceptance Criteria
All ten verification tests must pass before
proceeding to INC-07.

## INC-07: Recommendation Count

### Objective
Allow users to control the maximum number of
recommendations and view the current result count.

### Requirements
- Provide a recommendation limit selector.
- Default to 20 recommendations.
- Support provisional limits of 10, 20, 30, and 50.
- Apply the limit after filtering.
- Preserve the original recommendation order.
- Display the number of visible recommendations.
- Update the count when filters or limits change.
- Display a count of zero when no results exist.

### Constraints
- Use HTML, CSS, and vanilla JavaScript.
- Preserve the original recommendation data.
- Keep limit logic separate from rendering.
- Preserve existing functionality.
- Maximum limit is provisional pending backend agreement.

### Verification Tests
- T07-01: Limit selector defaults to 20.
- T07-02: All supported limits are selectable.
- T07-03: Recommendations respect the selected limit.
- T07-04: Result count displays correctly.
- T07-05: Filtering updates the result count.
- T07-06: Clear All restores the correct count.
- T07-07: Empty results display a count of zero.
- T07-08: Filtering occurs before limiting.
- T07-09: Previous functionality remains intact.

### Acceptance Criteria
All nine verification tests must pass before
proceeding to INC-08.

## INC-08: Song Links and API Attribution

### Objective
Provide clickable song links and an attribution
section for external music data providers.

### Requirements
- Make recommended song titles clickable.
- Open song links in a new browser tab.
- Validate URLs before creating links.
- Handle missing or invalid song links gracefully.
- Provide a clearly labeled API attribution section.
- Preserve existing recommendation functionality.

### Constraints
- Use vanilla JavaScript and CSS.
- Allow only HTTP and HTTPS links.
- Use secure external link attributes.
- Do not expose API credentials.
- Do not claim attribution to unconfirmed providers.

### Verification Tests
- T08-01: Recommended song titles are clickable.
- T08-02: Links correspond to the JSON response.
- T08-03: Links open in a new tab.
- T08-04: Missing links are handled gracefully.
- T08-05: Unsafe URLs are rejected.
- T08-06: API attribution section displays.
- T08-07: Previous functionality remains intact.

### Acceptance Criteria
All seven verification tests must pass before
proceeding to INC-09.

## INC-09: Loading and Progress Indicators

### Objective
Provide visual feedback while song information
and recommendations are being retrieved.

### Requirements
- Display a loading indicator during retrieval.
- Display a descriptive loading message.
- Disable the Discover button during retrieval.
- Prevent duplicate submissions.
- Hide the loading indicator when retrieval finishes.
- Restore the Discover button after success or failure.
- Preserve existing frontend functionality.

### Constraints
- Use vanilla JavaScript and CSS.
- Use asynchronous request handling.
- Use try/finally to restore the interface.
- Provide accessible loading status.
- Simulate network latency only for mock testing.

### Verification Tests
- T09-01: Loading indicator appears during retrieval.
- T09-02: Loading message displays correctly.
- T09-03: Discover button is disabled during retrieval.
- T09-04: Duplicate submissions are prevented.
- T09-05: Loading indicator disappears after success.
- T09-06: Discover button is restored after success.
- T09-07: Interface is restored after retrieval failure.
- T09-08: Previous functionality remains intact.

### Acceptance Criteria
All eight verification tests must pass before
proceeding to INC-10.

## INC-10: Error Handling and Warning Messages

### Objective
Provide clear, accessible feedback for unsuccessful
requests, invalid input, and incomplete music data.

### Requirements
- Display inline error messages instead of browser alerts.
- Handle invalid song URLs.
- Handle unsupported music services.
- Handle songs that cannot be identified.
- Handle data retrieval failures.
- Display warnings for incomplete song information.
- Handle empty recommendation results.
- Handle filters that produce no matching results.
- Clear stale results when a new search begins.
- Allow users to recover from errors.

### Constraints
- Use vanilla JavaScript and CSS.
- Follow the agreed JSON contract, pending backend approval.
- Do not expose internal error details to users.
- Use textContent for safe message rendering.
- Preserve existing frontend functionality.

### Verification Tests
- T10-01: Empty input displays an error.
- T10-02: Invalid URL displays an error.
- T10-03: Unsupported service displays an error.
- T10-04: Song not found displays an error.
- T10-05: Data retrieval failure displays an error.
- T10-06: Partial data displays a warning.
- T10-07: Empty recommendations display a message.
- T10-08: Filters with no matches display a message.
- T10-09: Stale results are cleared.
- T10-10: Successful submission clears previous errors.
- T10-11: Interface recovers after failure.
- T10-12: Previous functionality remains intact.

### Acceptance Criteria
All twelve verification tests must pass before
proceeding to backend integration.