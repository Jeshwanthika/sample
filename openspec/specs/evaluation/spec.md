# evaluation Specification

## Purpose
TBD - created by archiving change add-retrieval-evaluation. Update Purpose after archive.

## Requirements

### Requirement: Evaluation question set
The system SHALL load evaluation cases from a JSON file where each case has a question, an expected source file, an expected location and optional must-include keywords.

#### Scenario: Sample set
- **WHEN** `eval/questions.json` is loaded
- **THEN** at least 8 cases are returned, each with an expected source and location

### Requirement: Retrieval metrics
For each case the system SHALL record the rank of the first retrieved chunk whose source and location match the expectation (or none), and SHALL report hit rate (share of cases with a match) and mean reciprocal rank.

#### Scenario: One hit, one miss
- **WHEN** one case's answer is retrieved at rank 1 and another case's expected file doesn't exist
- **THEN** the first case has rank 1 and the second has no rank
- **AND** hit rate is 0.5 and MRR is 0.5

#### Scenario: Baseline on the sample notes
- **WHEN** the sample set is evaluated with the offline embedder
- **THEN** hit rate is at least 0.75

### Requirement: Optional answer keyword recall
When answers are requested, the system SHALL generate an answer for each case and report the share of its must-include keywords that appear in the answer (case-insensitive).

#### Scenario: Half the keywords present
- **WHEN** a case expects the keywords "water" and "xyzzy" and the answer mentions only water
- **THEN** that case's keyword recall is 0.5
