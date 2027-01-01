# live-page Specification

## Purpose

Lets the user open the viewer on their own devices over their private Tailscale network, and tells the truth about whether it can be reached.

## Requirements

### Requirement: Status tests the user's address
The `status` command SHALL request the page at the address the user was given, and SHALL report it as running only if that address answers.

#### Scenario: Everything works
- **WHEN** the page answers at its Tailscale address
- **THEN** `status` gives the address, who may open it, and that the address was tested

#### Scenario: Only this computer can reach it
- **WHEN** the page answers on this computer but not at its Tailscale address
- **THEN** `status` says other devices cannot open it, says how to repair it, and ends with an error code

#### Scenario: Page for this computer only
- **WHEN** the page was started with `--local`
- **THEN** `status` tests that local address and does not mention Tailscale problems

### Requirement: Start repairs an unreachable page
The `start` command SHALL restart a page that is running but does not answer at its address, keeping the same link and the same people allowed.

#### Scenario: Sharing has stopped
- **WHEN** the page runs on this computer, its Tailscale sharing has stopped, and `start` is run
- **THEN** the page is restarted and answers at the same address as before

#### Scenario: Repair does not work
- **WHEN** the address still does not answer after starting
- **THEN** `start` says so and ends with an error code instead of reporting success

### Requirement: Start never takes down a page it can't bring back
Before restarting a page, `start` SHALL check whether another program holds the page's Tailscale port, and if so SHALL leave the page running and say what to do.

#### Scenario: Someone else shares the page
- **WHEN** the page needs a restart, but its Tailscale port is held by a program that the page did not start
- **THEN** the page keeps running with the newly built models, and `start` explains the problem and ends with an error code

#### Scenario: Port held when nothing is running
- **WHEN** the page is not running and another program holds its Tailscale port
- **THEN** `start` uses the next free port and says that the link is different and why

### Requirement: The page says whether Claude is listening
The live page SHALL show whether a chat is waiting for comments right now.

#### Scenario: Listening
- **WHEN** a chat is waiting
- **THEN** the page says that Claude is listening

#### Scenario: Not listening
- **WHEN** no chat is waiting
- **THEN** the page says that comments are saved and Claude will see them next time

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
