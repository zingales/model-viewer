# Spec Delta

## ADDED Requirements

### Requirement: New versions open without losing the place
When a new version is ready, an open live page SHALL offer a button that names it. Pressing it SHALL show the new version beside the one it was made from. The page SHALL NOT change until the button is pressed.

#### Scenario: Same model is open
- **WHEN** the user is looking at a model and presses the button for its new version
- **THEN** both versions show side by side, with the angle, zoom, position and cut the user had

#### Scenario: Another model is open
- **WHEN** the new version belongs to a model that is not open
- **THEN** that model opens, showing the whole model

#### Scenario: Several options
- **WHEN** several new options were made from the same version
- **THEN** that version and the new options show together, up to the page's limit of versions

#### Scenario: Made from scratch
- **WHEN** the new version was not made from another one
- **THEN** it shows alone

#### Scenario: Unsaved comment
- **WHEN** the user is writing a comment or an answer and presses the button
- **THEN** the unsaved text is still there afterwards, on the version it was written for

#### Scenario: No new version
- **WHEN** the page was built again with no new version, such as after a changed note
- **THEN** the button says that the page was updated, and pressing it keeps what the user was looking at

#### Scenario: Ordinary reload
- **WHEN** the user reloads the page without the button
- **THEN** it starts with no model open, as before
