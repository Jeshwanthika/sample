# text-chunking Specification

## Purpose
TBD - created by archiving change add-text-chunking. Update Purpose after archive.

## Requirements

### Requirement: Fixed-size chunks with overlap
The system SHALL split text into chunks no longer than the configured chunk size, and consecutive chunks SHALL share approximately the configured overlap.

#### Scenario: Size limit
- **WHEN** a long text is chunked with size 200 and overlap 40
- **THEN** no chunk is longer than 200 characters

#### Scenario: Overlap
- **WHEN** a long text is chunked with overlap 60
- **THEN** the end of each chunk reappears at the start of the next one

#### Scenario: Nothing lost
- **WHEN** a text of 60 sentences is chunked
- **THEN** every sentence appears in at least one chunk

#### Scenario: Invalid settings
- **WHEN** overlap is greater than or equal to size
- **THEN** a ValueError is raised

### Requirement: Readable chunk boundaries
The system SHALL prefer to end a chunk at a sentence boundary, fall back to a space, and SHALL NOT start a chunk in the middle of a word.

#### Scenario: Sentence boundary
- **WHEN** text made of complete sentences is chunked
- **THEN** every chunk except possibly the last ends with a full stop

### Requirement: Chunks keep their source location
Each chunk SHALL keep its source file and page or heading, SHALL NOT span more than one page or section, and SHALL have an id that is identical when the same input is chunked again.

#### Scenario: Location and stable ids
- **WHEN** a page from "a.pdf" page 2 is chunked twice
- **THEN** every chunk is labelled "a.pdf, p. 2"
- **AND** both runs produce the same chunk ids
