# version-history Specification

## Purpose

Records what each version of a model was made from and which options the user picked, and keeps that history from being lost or quietly changed.

## Requirements

### Requirement: One command adds a version
Claude SHALL be able to add a version to a model with one command that takes its file, name, note and what it was made from, saves it last in that model, and updates the live page if it is running.

#### Scenario: Live page running
- **WHEN** a version is added while the live page runs
- **THEN** the page is built again and offers the new version, with no second command

#### Scenario: Several options at once
- **WHEN** Claude adds several options and asks for no build until the last one
- **THEN** the page is built once and offers them together

#### Scenario: No live page
- **WHEN** a version is added and no live page is running
- **THEN** the version is saved, and the command says that nothing was built

### Requirement: Wrong entries are refused
The command SHALL refuse an entry and leave `library.json` as it was if the model is unknown, the file is missing, the name is already used in that model, the note is empty, or "made from" is left out or names no earlier version.

#### Scenario: Made from is missing
- **WHEN** a version is added without saying what it was made from
- **THEN** it is refused, with the names and labels to choose from, and with how to say "from scratch"

#### Scenario: Older library
- **WHEN** a library has versions that do not say what they were made from
- **THEN** it still builds, and each such version counts as made from the one before it

### Requirement: Chats do not overwrite each other
Commands that change `library.json` SHALL read it again right before saving and SHALL let only one of them write at a time.

#### Scenario: Two chats at once
- **WHEN** two chats each add a version at the same moment
- **THEN** both versions are in the library

### Requirement: A changed file is noticed
The library SHALL keep a fingerprint of the file of each version added by the command, and a build SHALL stop, naming the version, if that file's content no longer matches.

#### Scenario: Old version overwritten
- **WHEN** the file of an earlier version was overwritten and the live page is built again
- **THEN** the build stops and names that version, and the live page keeps showing the last good build

#### Scenario: Change was meant
- **WHEN** Claude confirms that the new content is right for that version
- **THEN** the new fingerprint is saved and the build works again

#### Scenario: Same content, new file time
- **WHEN** a file is copied or synced and its content is the same
- **THEN** the build does not stop

#### Scenario: Version without a fingerprint
- **WHEN** a version has no fingerprint
- **THEN** it builds as before

### Requirement: Earlier libraries can be brought back
A dated copy of `library.json` SHALL be kept beside it whenever a command is about to change it, and whenever a build finds that it changed since the last copy.

#### Scenario: Edited by hand
- **WHEN** `library.json` was edited by hand and the viewer is built
- **THEN** a copy of the edited library is kept, next to the copies from before

#### Scenario: Nothing changed
- **WHEN** the viewer is built twice with the same library
- **THEN** no second copy is made

### Requirement: Picks say when and why
Recording a pick SHALL save its date and, if the user gave one, the reason, and the page SHALL show both with the picked version. Only the user's own choice may be recorded.

#### Scenario: Picked with a reason
- **WHEN** the user picks an option and says why
- **THEN** the list shows it as picked, with the date and the reason

#### Scenario: Changed mind
- **WHEN** the user picks another option from the same set and no version was made from the first
- **THEN** the pick moves to the other option

#### Scenario: Work already went on
- **WHEN** the user picks another option, but a later version was made from the first
- **THEN** the command refuses and says which versions follow from the first
