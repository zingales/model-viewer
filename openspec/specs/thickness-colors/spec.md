# thickness-colors Specification

## Purpose

Lets the user see and read how thick a model is, straight through, and says plainly where that can't be known.

## Requirements

### Requirement: The model is colored by thickness
The page SHALL color every shown version by the amount of solid material straight behind each part of its surface, with a legend that gives each color's range in the library's unit.

#### Scenario: Thin area
- **WHEN** the user turns on "Thickness" and a part is thinner than the lowest limit
- **THEN** that part has the strongest warning color on both of its sides

#### Scenario: Two versions
- **WHEN** two versions are side by side with "Thickness" on
- **THEN** both use the same colors for the same thickness

#### Scenario: Parts that overlap
- **WHEN** a model is made of closed parts that run into each other
- **THEN** the thickness goes through all of them to the far outside, not to a surface hidden inside

#### Scenario: Open surface
- **WHEN** there is no far side to measure to
- **THEN** that part is gray and the legend says "not measured"

#### Scenario: Mesh that isn't closed
- **WHEN** surfaces on a line through the model don't add up because the mesh has holes or loose sheets
- **THEN** that part is gray, and the model's label says about how much of it has no sure thickness

#### Scenario: Coarse model
- **WHEN** one large triangle covers both a thin edge and a thicker middle
- **THEN** each part of it has its own color, and the model itself is unchanged

#### Scenario: Sharp edge
- **WHEN** a part tapers to a sharp edge
- **THEN** the color follows the taper, so a narrow thin edge can be told from a wide thin area

### Requirement: The thickness can be read at a point
While "Thickness" is on, the page SHALL show the thickness at the point under the pointer, or at a tapped point on a touch screen.

#### Scenario: Pointing
- **WHEN** the user points at a 1.3 mm thick plate
- **THEN** the page shows 1.30 mm

### Requirement: Limits fit the work
A library SHALL be able to set the limits between colors, for all its models or for one, and the page SHALL use standard limits if none are set.

#### Scenario: Own limits
- **WHEN** a model sets limits of 0.4, 0.8, 1.3 and 3
- **THEN** the legend and colors use those

#### Scenario: Turned off
- **WHEN** a library sets its limits to `false`
- **THEN** the page has no "Thickness" button, unless one of its models has limits of its own

### Requirement: The page stays usable while measuring
The page SHALL measure only when asked, show its progress, and let the user keep turning the model meanwhile.

#### Scenario: Large model
- **WHEN** the user turns on "Thickness" for a version with millions of triangles
- **THEN** progress shows, the model can still be turned, and turning "Thickness" off stops the work

#### Scenario: Not enough memory
- **WHEN** a device can't measure the model
- **THEN** the page says so and goes on showing it in plain color

### Requirement: No promise about printing
The legend SHALL say that the colors show thickness only.

#### Scenario: Reading the legend
- **WHEN** "Thickness" is on
- **THEN** the legend says that enough thickness does not mean that a part will print or cast
