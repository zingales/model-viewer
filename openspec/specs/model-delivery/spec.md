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
