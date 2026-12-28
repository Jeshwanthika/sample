# embedding-index Specification

## Purpose
TBD - created by archiving change add-embedding-index. Update Purpose after archive.

## Requirements

### Requirement: Embed chunks as normalised vectors
The system SHALL convert each chunk's text into a vector with the configured embedding model, and every vector SHALL have unit length so that a dot product equals cosine similarity.

#### Scenario: Unit length
- **WHEN** two texts are embedded
- **THEN** each resulting vector has length 1

#### Scenario: Similar texts are closer
- **WHEN** "oxygen from water" is compared with "the oxygen comes from water" and with "python dictionaries"
- **THEN** the similarity to the first is higher than to the second

### Requirement: Persistent vector index
The system SHALL save the vectors, the chunk metadata and the embedding model name to the index directory, and SHALL reload them on start-up.

#### Scenario: Save and reload
- **WHEN** notes are ingested and the app is restarted
- **THEN** the reloaded index has the same number of chunks and identical vectors

### Requirement: Idempotent ingestion
The system SHALL NOT add a chunk whose id is already in the index.

#### Scenario: Re-ingest the same notes
- **WHEN** the same folder is ingested a second time
- **THEN** zero new chunks are added

### Requirement: Reject mismatched embedding models
The system SHALL refuse to load an index built with a different embedding model and SHALL tell the user to delete the index and re-ingest.

#### Scenario: Model changed
- **WHEN** an index built with one model is loaded with another
- **THEN** a ValueError is raised whose message tells the user to delete the index
