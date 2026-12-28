# document-loading Specification

## Purpose
TBD - created by archiving change add-document-loading. Update Purpose after archive.

## Requirements

### Requirement: Load PDF files page by page
The system SHALL extract the text of each non-empty PDF page as a separate record that stores the file name and the 1-based page number.

#### Scenario: Multi-page PDF
- **WHEN** a 3-page PDF is loaded
- **THEN** three records are returned with page numbers 1, 2 and 3
- **AND** each record's location reads "p. <number>"

#### Scenario: Blank page
- **WHEN** a PDF page has no extractable text
- **THEN** no record is created for that page

### Requirement: Load Markdown and text files by section
The system SHALL split Markdown files at headings into one record per section, storing the heading text, and SHALL treat a file without headings as a single section.

#### Scenario: Markdown with headings
- **WHEN** a Markdown file with sections "TCP vs UDP" and "DNS" is loaded
- **THEN** there is one record per section with its heading and no page number

### Requirement: Load a folder of notes
The system SHALL accept either a single file or a folder, and SHALL load every supported file (`.pdf`, `.md`, `.txt`) found in the folder recursively.

#### Scenario: Folder input
- **WHEN** the sample notes folder is loaded
- **THEN** records from all three sample files are returned

#### Scenario: Unsupported or missing file
- **WHEN** a single `.docx` file is given
- **THEN** a ValueError is raised
- **AND WHEN** the path does not exist, a FileNotFoundError is raised

### Requirement: Clean extracted text
The system SHALL normalise extracted text by joining words hyphenated across line breaks, collapsing repeated spaces, turning single line breaks into spaces and keeping paragraph breaks.

#### Scenario: Hyphenation and spacing
- **WHEN** the text "photo-\nsynthesis   is\ncool" is cleaned
- **THEN** the result is "photosynthesis is cool"
