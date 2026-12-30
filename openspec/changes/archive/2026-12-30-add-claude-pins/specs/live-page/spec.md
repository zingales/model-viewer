# Spec Delta

## ADDED Requirements

### Requirement: The page says whether Claude is listening
The live page SHALL show whether a chat is waiting for comments right now.

#### Scenario: Listening
- **WHEN** a chat is waiting
- **THEN** the page says that Claude is listening

#### Scenario: Not listening
- **WHEN** no chat is waiting
- **THEN** the page says that comments are saved and Claude will see them next time
