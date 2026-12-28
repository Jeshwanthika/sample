## Why
A study answer is only useful if the student can check it. Citations turn the model's `[n]` markers into file and page/section references. They also expose a common failure: the model citing a passage that was never given to it.

## What Changes
- Parse `[n]` markers in the answer, in order of first appearance, without duplicates.
- Map each valid number to its chunk's file, location and a short snippet.
- Report numbers that don't match any retrieved passage as invalid, and don't show them as sources.
- Show sources (and any invalid references) under every CLI answer.

## Capabilities
### New Capabilities
- `citations`: Turn answer markers into verifiable source references.

### Modified Capabilities
- None

## Impact
- New module `notes_rag/citations.py`. `Answer` gains `citations` and `invalid_refs`.
