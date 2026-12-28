# conversation Specification

## Purpose
Lets a student ask several questions in a row in chat, where follow-ups like "and why?" are understood in the context of earlier turns and still answered only from their notes.

## Requirements

### Requirement: First question is used as typed
In a new conversation, the system SHALL search for and answer the first question exactly as typed, without any extra LLM call.

#### Scenario: First turn
- **WHEN** "Where does the oxygen released in photosynthesis come from?" is the first question of a conversation
- **THEN** the standalone question equals the typed question
- **AND** the LLM is called exactly once (to answer)

### Requirement: Follow-ups are rewritten into standalone questions
For every turn after the first, when the configured LLM declares that it can rewrite (`can_rewrite` is true), the system SHALL make one LLM call that rewrites the follow-up into a standalone question using the recent turns, then retrieve and answer using that standalone question.

#### Scenario: Follow-up rewritten by the LLM
- **GIVEN** a conversation whose first question was about photosynthesis and an LLM whose rewrite returns "Why does photosynthesis release oxygen?"
- **WHEN** the student asks "and why?"
- **THEN** retrieval and the answer's `Question:` line use "Why does photosynthesis release oxygen?"
- **AND** the LLM is called exactly twice for this turn (rewrite, then answer)

#### Scenario: Rewrite prompt contains recent turns
- **WHEN** a follow-up is rewritten
- **THEN** the rewrite prompt contains, for each included earlier turn, its standalone question and its answer
- **AND** it contains the follow-up as typed
- **AND** it instructs the model to return only the rewritten question, not to answer it

#### Scenario: Empty rewrite falls back
- **WHEN** the LLM's rewrite is empty or whitespace
- **THEN** the offline fallback question is used instead

#### Scenario: Rewrite call fails
- **WHEN** the rewrite LLM call raises an error
- **THEN** the offline fallback question is used and the turn is still answered

### Requirement: Offline fallback without rewriting
When the configured LLM declares that it cannot rewrite (`can_rewrite` is false), the system SHALL NOT make a rewrite call and SHALL use the typed questions of the last `history_turns` turns, joined with spaces, followed by the follow-up, as the standalone question.

#### Scenario: Offline follow-up
- **GIVEN** the offline LLM and a first question "Where does the oxygen released in photosynthesis come from?"
- **WHEN** the student asks "and why?"
- **THEN** the standalone question is "Where does the oxygen released in photosynthesis come from? and why?"
- **AND** at least one passage is retrieved and the answer is not the not-found sentence

#### Scenario: Offline question stays bounded
- **GIVEN** the offline LLM, `history_turns` is 2 and four questions have been asked
- **WHEN** a fifth question is asked
- **THEN** the standalone question contains only the third, fourth and fifth typed questions

### Requirement: LLMs declare whether they can rewrite
Every LLM the system can use SHALL declare a boolean `can_rewrite`. The Groq LLM SHALL declare true, and the offline extractive LLM SHALL declare false.

#### Scenario: Groq can rewrite
- **WHEN** the Groq LLM is configured
- **THEN** `can_rewrite` is true

#### Scenario: Offline LLM cannot rewrite
- **WHEN** no Groq API key is set and the offline extractive LLM is used
- **THEN** `can_rewrite` is false
- **AND** follow-ups make no rewrite call

#### Scenario: Test double chooses the path
- **GIVEN** a fake LLM with `can_rewrite` set to true
- **WHEN** a follow-up is asked
- **THEN** the rewrite call is made

### Requirement: History is bounded
The system SHALL include at most the last `history_turns` turns (default 3) in the rewrite prompt, where a turn is one question together with its answer.

#### Scenario: Old turns dropped
- **GIVEN** `history_turns` is 2 and four turns have been asked
- **WHEN** a fifth question is rewritten
- **THEN** the rewrite prompt contains the third and fourth turns' questions and answers
- **AND** it does not contain the first or second turn's question or answer

### Requirement: Turn contents in the rewrite prompt
Each earlier turn included in the rewrite prompt SHALL consist of that turn's standalone question and its answer, where the answer is cut to at most 300 characters and has citation markers such as `[1]` removed. Turns whose answer was the not-found sentence SHALL still be included.

#### Scenario: Standalone question, not the typed one
- **GIVEN** a turn typed as "and why?" whose standalone question was "Why does photosynthesis release oxygen?"
- **WHEN** the next follow-up is rewritten
- **THEN** the rewrite prompt contains "Why does photosynthesis release oxygen?"

#### Scenario: Answer is shortened and citations removed
- **GIVEN** an earlier answer of 800 characters containing "[1]" and "[2]"
- **WHEN** the next follow-up is rewritten
- **THEN** the rewrite prompt contains at most the first 300 characters of that answer
- **AND** it contains neither "[1]" nor "[2]"

#### Scenario: Follow-up that refers to the previous answer
- **GIVEN** the previous answer mentions "RuBisCO"
- **WHEN** the student asks "what does it do?"
- **THEN** the rewrite prompt contains "RuBisCO"

#### Scenario: Not-found turn kept
- **GIVEN** the previous turn's answer was "I couldn't find this in your notes."
- **WHEN** the next follow-up is rewritten
- **THEN** that turn's standalone question and answer appear in the rewrite prompt

### Requirement: Answers stay grounded in the current turn
The answering prompt SHALL be built exactly as for a single question (current turn's passages plus the standalone question) and SHALL NOT include earlier answers, so citation numbers refer only to the current turn's passages.

#### Scenario: Earlier answer not in the answering prompt
- **WHEN** a follow-up is answered
- **THEN** the answering prompt does not contain the previous turn's answer text

### Requirement: Conversation can be reset
The system SHALL let the student clear the conversation, after which the next question is treated as a first question.

#### Scenario: Reset
- **WHEN** the conversation is reset and a question is asked
- **THEN** the standalone question equals the typed question and no rewrite call is made

### Requirement: Single-question commands stay stateless
The `ask`, `search` and `eval` commands SHALL behave exactly as before and SHALL NOT keep or use conversation history.

#### Scenario: Ask after a conversation
- **WHEN** questions have been asked in a conversation and `ask` is then called directly with "and why?"
- **THEN** the result is the same as calling `ask("and why?")` on a fresh pipeline

### Requirement: Chat shows what was searched
The CLI `chat` command SHALL keep one conversation across turns, print `(searched: <standalone question>)` before the answer when it differs from the typed question, and SHALL start a new conversation when the student types `/reset`.

#### Scenario: Chat follow-up
- **WHEN** the user runs `python cli.py chat`, asks "Where does the oxygen released in photosynthesis come from?" and then "and why?"
- **THEN** the second answer is preceded by a `(searched: ...)` line containing the standalone question

#### Scenario: Chat reset
- **WHEN** the user types `/reset` in chat
- **THEN** a confirmation is printed and the next question is searched as typed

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
