# pins Specification

## Purpose

Lets the user and Claude point at exact places on a model, ask and answer about them, and find those points again later.

## Requirements

### Requirement: Claude can place a pin
Claude SHALL be able to pin a point on a model, given in the source file's own coordinates, with a note, the versions it applies to and optional answer choices, without building the models again.

#### Scenario: Pin on an open live page
- **WHEN** Claude publishes a pin while the page is open
- **THEN** a "New pin from Claude" button appears within a few seconds, and pressing it opens the pin's view

#### Scenario: Telling them apart
- **WHEN** a model has pins from Claude and comments from the user
- **THEN** they have different colors and are named as Claude's or the user's in the list, and share one set of numbers

#### Scenario: Unknown version
- **WHEN** a pin names a version that is not in the library
- **THEN** the pin is refused with a clear message

### Requirement: A pin is checked before the user sees it
A new pin SHALL stay hidden from the user until Claude publishes it, and publishing SHALL be refused unless a picture was made of the pin exactly as it is now.

#### Scenario: Something is in the way
- **WHEN** another part of the model covers the pinned point in the chosen view
- **THEN** making the picture says so

#### Scenario: Hidden pin
- **WHEN** a pin has not been published
- **THEN** no page and no visitor receives it

#### Scenario: Changed after the picture
- **WHEN** a pin's point, view or versions change after its picture was made
- **THEN** publishing is refused until there is a new picture

### Requirement: Few open pins
Publishing SHALL be refused while five pins from Claude are open, unless Claude states that the user asked for more.

#### Scenario: A sixth pin
- **WHEN** five pins from Claude are open and another is published
- **THEN** it is refused, with the list of open pins

### Requirement: The user answers a pin once
The user SHALL be able to give a pin one answer, by text or by an answer choice, and SHALL be able to change it until the chat has read it. Only the user can set an answer.

#### Scenario: Answer by choice
- **WHEN** the user presses one of the pin's choices
- **THEN** that choice is saved as the answer and goes to the chat

#### Scenario: Already read
- **WHEN** the chat has read the answer
- **THEN** the page shows it as read, and it can no longer be changed

### Requirement: Saving sends
On a live page, saving a comment or an answer SHALL send it to the chat with no further step.

#### Scenario: Several in a row
- **WHEN** the user saves several comments or answers with less than 30 seconds between them
- **THEN** the chat receives them together, once 30 seconds pass with nothing new

#### Scenario: Nobody is listening
- **WHEN** the user saves something and no chat is listening
- **THEN** it is kept, and is delivered the next time a chat looks

#### Scenario: Sent file
- **WHEN** a comment is saved in a page opened from disk
- **THEN** it stays in that browser, and "Copy all as text" is offered

### Requirement: Pins and comments can be resolved
The user and Claude SHALL each be able to resolve and reopen any pin or comment, with an optional one-line outcome.

#### Scenario: Resolved
- **WHEN** a pin is resolved
- **THEN** it no longer shows on the model, and its number, note, answer and outcome are kept

#### Scenario: Looking back
- **WHEN** the user picks "Resolved" or "All" in the list and chooses a resolved pin
- **THEN** its view opens and its circle shows while it is chosen

#### Scenario: Old comments
- **WHEN** a comment was marked done before this change
- **THEN** it shows as resolved, with its reply kept

### Requirement: Circles show only where they apply
A pin from Claude SHALL show only on the versions it names. A user's comment SHALL show on the version it was made on, and faded on later versions of that model.

#### Scenario: A flaw in some versions
- **WHEN** a pin names versions 2 to 4, and versions 4 and 5 are shown side by side
- **THEN** its circle is on version 4 and not on version 5

#### Scenario: Checking a fix
- **WHEN** the user commented on version 2, and versions 2 and 3 are shown side by side
- **THEN** the circle is normal on version 2 and faded on version 3

#### Scenario: New version
- **WHEN** a new version is added to a model
- **THEN** Claude's pins do not show on it until Claude adds that version to them

### Requirement: Pins stay out of sent files
A viewer file made to be sent SHALL contain no pins or comments unless they were asked for when building it.

#### Scenario: Ordinary build
- **WHEN** a file is built without asking for pins
- **THEN** it contains none of their text

#### Scenario: Pins asked for
- **WHEN** a file is built with pins
- **THEN** only published, unresolved pins from Claude are in it, and answers stay in the reader's browser
