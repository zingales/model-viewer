# Spec Delta

## ADDED Requirements

### Requirement: Building works out only what is new
A build SHALL reuse its saved results for every version that is unchanged and has only unchanged versions before it, and SHALL give the same data as a build without saved results.

#### Scenario: A version is added at the end
- **WHEN** a version is added last to a model that was built before
- **THEN** only the new version is worked out

#### Scenario: An earlier version changes
- **WHEN** an earlier version is replaced, removed or moved in the list
- **THEN** that place in the list and everything after it are worked out again

#### Scenario: Files moved
- **WHEN** the model files are in another folder or have a new time, with the same content
- **THEN** nothing is worked out again

#### Scenario: Fresh copy of the scripts
- **WHEN** the same scripts are used with other line endings
- **THEN** nothing is worked out again

#### Scenario: Same data
- **WHEN** a model is built one version at a time, and built again with no saved results
- **THEN** both give exactly the same data

#### Scenario: Saved result is damaged
- **WHEN** a saved result no longer gives its version's triangles
- **THEN** the build stops and names it, or works it out again
