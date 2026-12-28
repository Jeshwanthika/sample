# answer-generation Specification

## Purpose
TBD - created by archiving change add-grounded-answers. Update Purpose after archive.

## Requirements

### Requirement: Grounded prompt
The system SHALL send the LLM a system message instructing it to answer only from the provided passages, and a user message containing the retrieved chunks numbered by rank and labelled with their location, followed by the question.

#### Scenario: Prompt structure
- **WHEN** a prompt is built for a question with retrieved hits
- **THEN** the system message contains the "ONLY" grounding rule
- **AND** the user message starts with "Context passages:", contains "[1] (<source>, <location>)" and ends with "Question: <question>"

### Requirement: Not-found answer without an LLM call
When retrieval returns no chunks, the system SHALL answer "I couldn't find this in your notes." and SHALL NOT call the LLM.

#### Scenario: Nothing retrieved
- **WHEN** generation is requested with zero hits
- **THEN** the answer is the not-found sentence
- **AND** the LLM was not called

### Requirement: Answer questions end to end
The system SHALL retrieve chunks for a question, generate an answer with the configured LLM, and return the answer with the hits and prompts used.

#### Scenario: Ask with an LLM
- **WHEN** a question is asked and an LLM is configured
- **THEN** the LLM is called exactly once and its reply is returned as the answer

### Requirement: Offline fallback
When no Groq API key is available, the system SHALL still answer using sentences extracted from the retrieved passages, with citation numbers.

#### Scenario: No API key
- **WHEN** "Where does the oxygen released in photosynthesis come from?" is asked offline
- **THEN** the answer mentions water and includes a citation marker
