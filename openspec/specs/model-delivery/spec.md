# model-delivery Specification

## Purpose

Gets model data to the browser exactly as it is in the source files, without sending again what the browser already has.

## Requirements

### Requirement: Unchanged models are not downloaded again
A model whose source files and settings did not change SHALL keep the same data address from one build to the next while the build's saved results are kept, so a browser can use the copy it already has.

#### Scenario: Another model gets a new version
- **WHEN** one model in a library gets a new version and the page is built again
- **THEN** every other model keeps its data address

#### Scenario: Nothing changed
- **WHEN** the same library is built twice at different times
- **THEN** every model has the same data address in both builds

#### Scenario: The model itself changed
- **WHEN** a model gets a new version
- **THEN** its data address is different, so no browser shows old data as new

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
