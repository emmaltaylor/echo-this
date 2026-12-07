# MASTER CONTEXT DOCUMENT (PROMPT 0)

## Project Information

- Project: Echo This
- Course: CS 4398 - Advanced Software Engineering Project
- Developer: Emma Taylor
- Role: Person C - Front End and Quality Assurance
- Branch: feature/frontend
- Development methodology: Module of Thought (MoT)

## Context Documents
SRS: https://docs.google.com/document/d/1PPXaw9gsugRwTeAPgpw8xXcRGoXt7AeuCHdgOu1aH8U/edit?tab=t.0
Project Description: https://userweb.cs.txstate.edu/~rp31/projDescr5394.htm
MoT process document: https://canvas.txstate.edu/courses/2744796/files/folder/MoTtutorial?preview=406586521
Assigned Tasks: file:///C:/Users/emmal/Downloads/Echo%20This%20Task%20Lists%20by%20Person%20(1).pdf
API findings: file:///C:/Users/emmal/Downloads/Echo%20This%20Music%20API%20Research%20Findings.pdf
UML diagram: file:///C:/Users/emmal/Downloads/EchoThis_UML_Diagrams.pdf
Descriptions of UML diagram: file:///C:/Users/emmal/Downloads/UML%20Diagrams%20Descriptions.pdf

## 1. Domain Background and Theory

Echo This is a web-based music recommendation application.
Users submit a song URL and receive recommendations based on
shared musical characteristics and relationships.

Recommendations explain why songs were selected through
the following match types:

- Producer Match: Songs share a producer.
- BPM Match: Songs are within 5 BPM of each other.
- Playlist Match: Songs appear in the same playlist,
  when reliable playlist data is available.

Recommendations are ranked by the number of match tags,
with alphabetical ordering used to break ties.

Multiple selected filters use AND logic.

## 2. System Architecture Overview

The application follows the Model-View-Controller (MVC)
architectural style.

### Model
- Song information and recommendation data.
- External music data retrieval.
- Matching, ranking and filtering logic.

### View
- Song URL input and submission controls.
- Submitted song information.
- Recommendation results and match tags.
- Filter and result-count controls.
- Loading indicators, warnings and error messages.

### Controller
- Receives user actions and requests.
- Coordinates recommendation processing.
- Communicates results and errors to the view.

The frontend must remain separated from external API
integrations and core recommendation algorithms.

## 3. Component Specifications

Person C is responsible for:

- Designing the frontend interface.
- Defining the JSON contract with Person B.
- Creating mock JSON responses for independent development.
- Displaying submitted songs and recommendations.
- Implementing filter controls.
- Implementing result-count controls.
- Displaying loading, error and empty states.
- Providing external song links and API attribution.
- Connecting the frontend to the backend.
- Writing JavaScript unit tests.
- Conducting acceptance testing.
- Documenting setup and execution instructions.

The frontend must comply with the SRS functional
requirements FR-1 through FR-23 and support all three
documented use cases.

## 4. Performance Metrics and Thresholds

Track the following metrics for each increment:

- Number of tests executed.
- Number of tests passed and failed.
- Test pass percentage.
- Regression test results.
- Requirements verified.
- Defects identified and resolved.

Verification thresholds:

- Green: 100% of applicable tests pass.
- Yellow: 80% to less than 100% pass.
- Red: Less than 80% pass or a critical failure occurs.

An increment must reach the green zone before proceeding.

The interface must provide visible feedback during
recommendation processing.

Exact backend response-time requirements remain pending
API selection and performance evaluation.

## 5. Technical Constraints

Proposed technology stack:

- HTML
- CSS
- JavaScript
- Python backend
- JavaScript unit testing
- Git and GitHub
- Visual Studio Code

Development rules:

- Implement one capability per increment.
- Define expected behavior and tests before implementation.
- Preserve previously verified functionality.
- Follow separation of concerns and MVC principles.
- Use clear names and readable, maintainable code.
- Document functions and important design decisions.
- Never expose API credentials in frontend code.
- Never fabricate unsupported recommendation matches.
- Handle missing information without crashing.
- Record actual prompts, test results and corrections.
- Do not report unexecuted tests as passing.
- Keep changes within Person C's assigned scope.

## 6. Dependencies and Prerequisites

Person A is responsible for external music APIs and data
retrieval.

Person B is responsible for backend services, data models,
matching algorithms, ranking and filtering logic.

Person C will initially develop against mock responses
until the backend becomes available.

Pending team decisions:

- Final JSON request and response contract.
- Backend endpoint structure.
- Final external API selection.
- Playlist Match feasibility.
- Maximum recommendation count (80 proposed).
- Final frontend and backend directory structure.
- Shared UML architecture.

The default recommendation count is 20.

Mock responses must be clearly identified as simulated data.

## 7. Agent Development Instructions

At the beginning of each development session, use this
document as persistent project context.

For every increment:

1. Identify the capability and its dependencies.
2. Identify the relevant SRS requirements.
3. Define expected behavior and verification criteria.
4. Derive test cases before implementation.
5. Implement only the current capability.
6. Execute applicable tests and regression tests.
7. Record actual verification results.
8. Correct failures before continuing.

For critical checkpoints, additionally document risks,
failure indicators, isolation testing, mitigation and
rollback procedures.

If requirements are unclear or depend on another team
member, identify the dependency rather than silently
making a permanent architectural decision.

## 8. Reference Materials

- Echo This Software Requirements Specification, v1.0
- Echo This Task Lists by Person
- Echo This Music API Research Findings
- Course Project Process and Submission Materials
- Module of Thought_instr.md
- Course MVC reference materials
