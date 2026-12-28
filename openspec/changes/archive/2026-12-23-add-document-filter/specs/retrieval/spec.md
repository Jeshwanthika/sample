## ADDED Requirements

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
