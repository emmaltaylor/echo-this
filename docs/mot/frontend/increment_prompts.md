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
