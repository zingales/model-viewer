# view-links Specification

## Purpose

Lets a line in the chat open the viewer at exactly the versions, angle, zoom and cut that it talks about.

## Requirements

### Requirement: Every published pin and comment has a link
The live page SHALL open the exact view of a pin or comment when its address ends in `#` and that number.

#### Scenario: Opening a link
- **WHEN** the user opens a link to pin 7
- **THEN** the page opens pin 7's versions, angle, zoom and cut, with its note showing

#### Scenario: Resolved pin
- **WHEN** the link is to a resolved pin
- **THEN** the same view opens, and the pin is marked as resolved

#### Scenario: No such pin
- **WHEN** the number does not exist or its versions are no longer in the library
- **THEN** the page says so and shows the list of models

### Requirement: The user chooses what to open
A page opened without a pin's number SHALL start with no model open and ask the user to choose one from the list.

#### Scenario: Opening or reloading
- **WHEN** the user opens or reloads the page without a number in its address
- **THEN** no model is downloaded, and the page says to choose a model

#### Scenario: Phone
- **WHEN** the same page is opened on a phone
- **THEN** the list of models is already showing

### Requirement: The pinned area fits the screen
Opening a view SHALL show the whole circled area on any screen size.

#### Scenario: Phone
- **WHEN** a view made on a wide screen with two versions side by side is opened on a phone
- **THEN** the whole circle is visible on each version shown

### Requirement: Views are set by size
Claude SHALL be able to set a view by the width to show, in the library's unit, and a direction, and SHALL get a view facing the surface if no direction is given.

#### Scenario: Small detail
- **WHEN** Claude asks for 8 mm around a point with no direction
- **THEN** the view faces the surface at that point and shows about 8 mm across

### Requirement: The picture matches the link
The picture made for a pin SHALL come from the viewer itself, showing the same view that the link opens.

#### Scenario: Picture in chat
- **WHEN** Claude makes a pin's picture and the user opens its link on a screen of the same shape
- **THEN** both show the same versions, angle, zoom and cut
