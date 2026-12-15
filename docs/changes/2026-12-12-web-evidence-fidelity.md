# Change Proposal: Preserve public edition evidence

## Problem

The web-newsletter workflow recorded in `2026-12-12-ainews-prompt-reference`
requires the published edition as its sole evidence. Review probes found that
flattened superscripts change quantities, accessibility-only hiding removes
visible text, a symmetric delivery window admits future editions, and harmless
footer comments prevent complete editions from being read.

## Decisions

- Exclude hidden and inert content before matching the publication index,
  article identity or evidence. An invisible title or date cannot establish
  an issue match. Record the positions of filtered references without
  disclosing their URLs so the reader can detect missing required resources.

- Group eligible issues using the same unchanged profile within one email run.
  Validate the request and publication prefix locally before any request to
  the publisher. A batch of invalid inputs requires no public index read.
  The batch reader downloads, validates, parses and indexes that publication's
  index once; each subject and receipt still resolves independently. No cache
  survives the invocation. Intake uses one batch per profile group, even
  for one fresh issue. Preserve the standalone single-issue interface.
  In the private scratch directory, serialize `requests.json` as a JSON array
  of objects containing only `subject` and `received`, in mailbox snapshot order.
  Run `python3 -I -B '<repository>/skills/email/web_issue.py' --batch '<profile>'`
  with complete trusted paths quoted as in [Profile and reader](../../skills/email/web-issue.md#profile-and-reader).
  Read every line of `batch.jsonl`. Each successful issue's ordinary records
  are wrapped as `{"request": 0, "record": {...}}`, with a zero-based request
  ordinal; failures emit only `{"request": 0, "hold": "reason"}`. Require
  exactly one complete record sequence ending in `end`, or one hold, for each
  request, followed by `{"batch_end": N}` matching the input count. A nonzero
  exit or missing batch end invalidates the entire output; a per-issue hold
  leaves only that issue pending for fresh or non-exit holds (see
  [Compose and check](../../skills/email/web-issue.md#compose-and-check)). Apply all identity, prompt, counts, coverage,
  save and mailbox checks separately. Never reuse a sibling's proof.
- Decode HTML strictly with BOM, HTTP charset, then the first in-document
  charset in the first 1024 bytes, in that order; use UTF-8 when none exists.
  Support common HTML text encodings, reject unsupported declarations or
  invalid byte sequences, and preserve the original download byte limit.
- Accept root-relative and absolute HTTPS edition links with exactly the
  configured origin and the existing literal prefix plus single slug.
  Credentials, ports, queries, fragments, redirects and other origins remain
  outside the edition fetch boundary; do not URL-join edition targets.
- Prefer unambiguous outer edition identity fields. For each absent field,
  accept an unambiguous title or timestamp inside the sole article, checking
  it against the index. Outer identity still separates internal story headings.
- Resolve reference hrefs against the validated canonical edition URL without
  fetching them. Reject conflicting base declarations. Emit only syntactically
  public HTTPS references without credentials, nonstandard ports or queries;
  retain labels and offsets. This does not establish DNS or destination safety.
- Accept the exact registration example with `## Reader` at the start of
  the file, as well as titled profiles; retain exact headings and validation.
- Serialize superscript boundaries as `[superscript]` and `[/superscript]`.
  These mark original formatting, not an inferred exponent: superscripts may
  also be footnotes. Composition must preserve that distinction. Reference
  offsets, character counts and the text hash describe the annotated text.
- Exclude HTML `hidden` subtrees before text, media and references, retaining
  their outside tails. Hold an article with a hidden ancestor. Keep visually
  visible `aria-hidden` text; accessibility hiding alone is not visual hiding.
- Require publication at or before receipt, with at most 48 elapsed hours.
- Accept complete trailing comments and whitespace after the closing HTML
  tag; retain truncation and parser-damage checks.

## Verification and observation

Use offline regressions for exponents, footnotes, visibility, delivery-window
boundaries and footer comments. Confirm each changed behavior against the
unfixed code. By 2026-12-26, review unresolved reads and checked notes for
altered figures, missing qualifications and wrong-edition matches.
