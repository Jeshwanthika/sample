## Context
The numbering is set by retrieval rank (change 4) and shown in the prompt (change 5). This change closes the loop by mapping numbers back to sources.

## Goals / Non-Goals
**Goals:** accurate file + location; detect invented references.
**Non-Goals:** verifying that the cited passage actually supports the claim (an advanced "grounding check").

## Decisions
- **Regex `\[(\d+)\]`**: simple and matches the format the system prompt asks for.
- **Order of first appearance, deduplicated**: reads naturally under the answer.
- **Invalid references reported, not hidden silently**: seeing `⚠ cited passages that don't exist: [7]` teaches you how models fail.
- **160-character snippet**: enough to recognise the passage without flooding the output.

## Risks / Trade-offs
- A cited passage might not really support the sentence. Read the snippet; an advanced grounding check can automate this.
- If the model uses another format (e.g. "(1)"), no citations are found. The prompt asks explicitly for square brackets.

## Learning notes
Compare `ask` output with `--show-context`: are the cited passages really the ones that contain the facts? This is how you build intuition for whether to trust an answer.
