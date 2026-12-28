## MODIFIED Requirements

### Requirement: Map citation markers to sources
The system SHALL find citation markers in the answer and map each one that matches a retrieved passage's rank to that passage's file, location and a short snippet, listed once each in order of first appearance. A marker is `[n]`, `【n】`, `【n†…】`, `［n］` or `〔n〕`, or a fullwidth group such as `【1, 2】` (one marker per number). Text inside inline or fenced code SHALL NOT be treated as a marker.

#### Scenario: Valid citations
- **WHEN** the answer "From water [1]. Also ATP [1][2]." is parsed against hits whose first passage is the photosynthesis PDF page 2
- **THEN** citations [1] and [2] are returned, in that order
- **AND** citation [1] reads "[1] biology_photosynthesis.pdf, p. 2"

#### Scenario: Fullwidth markers
- **WHEN** the answer "From water【1】. Also ATP【2†L3-L5】 and NADPH［3］〔1〕." is parsed against four retrieved passages
- **THEN** citations 1, 2 and 3 are returned, in that order, with no invalid references

#### Scenario: Grouped fullwidth marker
- **WHEN** the answer "Light and CO₂ limit it【1, 3】." is parsed against four retrieved passages
- **THEN** citations 1 and 3 are returned

## ADDED Requirements

### Requirement: Answer text uses one citation style
The answer text returned by the system SHALL have every recognised citation marker outside code rewritten to the `[n]` form, one number per bracket, so all clients see the same style. Grouped ASCII brackets such as `[1, 2]` SHALL be left unchanged.

#### Scenario: Fullwidth markers rewritten
- **WHEN** the LLM answers "Oxygen comes from water【1】 via photolysis【2†L4】【1, 3】."
- **THEN** the returned answer text is "Oxygen comes from water[1] via photolysis[2][1][3]."
- **AND** its citations are 1, 2 and 3

#### Scenario: ASCII answers unchanged
- **WHEN** the LLM answers "Oxygen comes from water [1]. Lists look like [1, 2]."
- **THEN** the returned answer text is exactly the same

#### Scenario: Answer from the offline LLM
- **WHEN** a question is answered by the offline extractive LLM
- **THEN** the answer text and citations are the same as before this change

### Requirement: Code is not a citation
Bracketed numbers inside inline code (`` `…` ``) or fenced code blocks (```` ``` ````) SHALL NOT be parsed as citations, reported as invalid references, or rewritten.

#### Scenario: Index in inline code
- **WHEN** the answer "Use `xs[1]` and `ys[9]` to read items [2]." is parsed against four retrieved passages
- **THEN** the only citation is 2 and there are no invalid references
- **AND** the answer text is unchanged

#### Scenario: Fenced code block
- **WHEN** the answer contains a fenced code block with `print(data[7])` followed by the sentence "See [1]."
- **THEN** the only citation is 1 and 7 is not reported as invalid
