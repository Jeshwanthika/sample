## Context
Real vector databases store metadata next to each vector (file, page, tags, date) and filter on it before or during the similarity search. Our chunks already carry `source`, so this is a small change.

## Goals / Non-Goals
**Goals:** filter by file name substring; ranks still start at 1 after filtering; a helpful error when nothing matches.
**Non-Goals:** filtering by page range, tags or dates (try these as your own follow-up changes).

## Decisions (suggested; you may decide differently and update this file)
- **Filter before ranking** (pre-filtering): build a boolean mask over `store.chunks`, score only masked rows, then take top-k. *Rejected:* post-filtering (take top-k, then drop non-matching chunks), which can return fewer than k results, or none, even when matching chunks exist.
- **Substring, case-insensitive**: `--source bio` matches `biology_photosynthesis.pdf`.

## Risks / Trade-offs
- A loose substring can match several files; that's acceptable and even useful (e.g. `--source .md`).

## Hints
- In `VectorStore.search`, add `allowed: set[int] | None` (row indexes) or a predicate; set excluded scores to `-inf` before `argsort`.
- Keep `rank` numbering starting at 1 *after* filtering, since citations depend on it.
