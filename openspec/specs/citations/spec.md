# citations Specification

## Purpose
TBD - created by archiving change add-source-citations. Update Purpose after archive.

## Requirements

### Requirement: Map citation markers to sources
The system SHALL find `[n]` markers in the answer and map each one that matches a retrieved passage's rank to that passage's file, location and a short snippet, listed once each in order of first appearance.

#### Scenario: Valid citations
- **WHEN** the answer "From water [1]. Also ATP [1][2]." is parsed against hits whose first passage is the photosynthesis PDF page 2
- **THEN** citations [1] and [2] are returned, in that order
- **AND** citation [1] reads "[1] biology_photosynthesis.pdf, p. 2"

### Requirement: Report invalid citations
The system SHALL report markers whose number doesn't match any retrieved passage as invalid references and SHALL NOT list them as sources.

#### Scenario: Invented reference
- **WHEN** the answer cites [9] but only 4 passages were retrieved
- **THEN** no citation is listed for 9
- **AND** 9 is reported as an invalid reference

### Requirement: Answers include their sources
Every answer returned by the system SHALL include its parsed citations and invalid references.

#### Scenario: Ask returns sources
- **WHEN** a question answerable from the notes is asked
- **THEN** the answer has at least one citation and no invalid references
