# Spec Delta

## ADDED Requirements

### Requirement: A new version sends only what is new
Adding a version at the end of a model SHALL leave the data of its earlier versions unchanged, so a browser that has them downloads only the new version's own data.

#### Scenario: Versions 4 and 5
- **WHEN** a browser has versions 1 to 3 and versions 4 and 5 are added one after the other
- **THEN** each time it downloads only data that no earlier version has

#### Scenario: An earlier version changes
- **WHEN** an earlier version is replaced, removed or moved in the list
- **THEN** later versions may be downloaded again, and all of them show correctly

### Requirement: Only what is shown is loaded
The page SHALL download only the data needed for the versions the user ticks.

#### Scenario: Opening one version
- **WHEN** the user opens one version of a model that has many
- **THEN** data used only by other versions is not downloaded

#### Scenario: Ticking another version
- **WHEN** the user ticks another version of an open model
- **THEN** only the missing data is downloaded, with the progress circle showing its size

### Requirement: Models stay exact
Every version SHALL have exactly the triangles of its source file, with no rounding, and the build SHALL stop if one does not.

#### Scenario: Check of every version
- **WHEN** the viewer check compares each version with its source file
- **THEN** all of them match
