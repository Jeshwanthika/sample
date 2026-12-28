## ADDED Requirements

### Requirement: Conversation turns can be filtered by source
A conversation turn SHALL accept an optional source filter and, when given, SHALL apply it to that turn's retrieval exactly as for a single question. The filter SHALL NOT change how the standalone question is built.

#### Scenario: Filtered follow-up
- **GIVEN** a conversation whose first question was "What are the layers?"
- **WHEN** the student asks "and why?" with source filter "networks"
- **THEN** every hit comes from `computer_networks.md`
- **AND** the standalone question is the same as it would be without the filter

#### Scenario: Unknown source in a conversation
- **WHEN** a turn is asked with source filter "chemistry" and no such file is indexed
- **THEN** a ValueError is raised that lists the indexed file names
- **AND** the turn is not added to the conversation's history

#### Scenario: No filter
- **WHEN** a turn is asked without a source filter
- **THEN** the conversation behaves exactly as before
