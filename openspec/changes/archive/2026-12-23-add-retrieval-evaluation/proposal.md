## Why
Tuning chunk size, `top_k` or the embedding model by gut feeling is unreliable: some questions improve while others silently break. A small evaluation set with known answer locations gives numbers to compare: does a change make retrieval better or worse?

## What Changes
- Add an eval file format: question, expected source file, expected location, and optional must-include keywords.
- Measure hit rate@k (was the right page/section retrieved?) and MRR (how high was it ranked?).
- Optionally generate answers and measure keyword recall.
- Add `python cli.py eval` with a per-question table and a summary.
- Ship `eval/questions.json` with 9 questions about the sample notes.

## Capabilities
### New Capabilities
- `evaluation`: Measure retrieval (and optionally answer) quality on a question set.

### Modified Capabilities
- None

## Impact
- New module `notes_rag/evaluation.py`, new file `eval/questions.json`, new CLI command `eval`.
