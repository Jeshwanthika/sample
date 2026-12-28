# retrieval Specification

## Purpose
TBD - created by archiving change add-similarity-retrieval. Update Purpose after archive.

## Requirements

### Requirement: Rank chunks by similarity to the question
The system SHALL embed the question with the index's embedding model and return at most `top_k` chunks ordered from most to least similar, each with its rank (starting at 1) and similarity score.

#### Scenario: Relevant chunk ranked first
- **WHEN** the question "Where does the oxygen released in photosynthesis come from?" is asked against the sample notes
- **THEN** the first hit is from the photosynthesis PDF, page 2
- **AND** ranks are 1, 2, 3… with non-increasing scores
- **AND** no more than `top_k` hits are returned

### Requirement: Drop weak matches
The system SHALL exclude chunks whose similarity score is below `min_score`.

#### Scenario: Unrelated question
- **WHEN** a question unrelated to any note is asked with a high `min_score`
- **THEN** no hits are returned

### Requirement: Reject empty questions
The system SHALL raise an error for an empty or whitespace-only question.

#### Scenario: Blank question
- **WHEN** the question is "   "
- **THEN** a ValueError is raised

### Requirement: Retrieval can be inspected without an LLM
The CLI SHALL provide a `search` command that prints each hit's rank, score, source location and text without calling the LLM.

#### Scenario: Search command
- **WHEN** the user runs `python cli.py search "Why do leaves look green?"`
- **THEN** ranked hits with scores and locations are printed

### Requirement: Filter retrieval by source document
The system SHALL accept an optional source filter and, when given, SHALL only rank chunks whose file name contains the filter text (case-insensitive), with ranks starting at 1.

#### Scenario: Restrict to one file
- **WHEN** "What are the layers?" is retrieved with source filter "networks"
- **THEN** every hit comes from computer_networks.md
- **AND** the first hit has rank 1

#### Scenario: Filter keeps k results
- **WHEN** a filter matches a file with at least `top_k` chunks
- **THEN** exactly `top_k` hits are returned (subject to `min_score`)

#### Scenario: No matching file
- **WHEN** the source filter is "chemistry" and no such file is indexed
- **THEN** a ValueError is raised that lists the indexed file names

#### Scenario: No filter
- **WHEN** no source filter is given
- **THEN** retrieval behaves exactly as before
