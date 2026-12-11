# Change Proposal: Name the failed check in X lookups and keep Articles readable past odd link text

## Summary

The X Post Lookup helper reports every failed shape check as a bare `incomplete`, so a paid call that fails leaves no evidence of why. Add a fixed check identifier to that outcome, chosen from a closed list in the helper, so the next failure names its cause without exposing any content. Separately, stop discarding a whole Article because one of its URL entities carries text that is not a checkable absolute `http(s)` URL: count it as an unverified reference instead. Structural validation, identity, media association and every other check stay as strict as before.

## Problem

The run record `2026-12-10-ambition-bottleneck-summary` asked `x_lookup.py article` for a public X Article twice. Both calls printed `incomplete` and exited 1. The account credit fell by USD 0.10 around the first call and by 0.00 around the second (a repeat within the same UTC day, which X bills once). A `parent-media ... articles` call on the same carrier six seconds earlier succeeded and returned the Article identity. On 2026-12-06 (`2026-12-06-bookmark-check-x-api`, slot 11) the same mode, with the same request route and field set, read another Article with 14 images for a USD 0.08 debit. The debit pattern fits a billed HTTP 200 whose projection the helper then rejected. Because the helper deliberately keeps no raw response, the cause cannot be determined after the fact, and finding it would take further paid calls. The run record lists a sanitized failure diagnostic as a candidate mechanism. This change serves the principles of adopting a mechanism only from a recorded need, measuring its effect after adoption, and keeping no response content when a call fails.

Static analysis of every check reachable in `article` mode (see Decisions) ranks the content-dependent checks that this Article could fail and the 2026-12-06 Article passed:

1. `article_references` requires each `article.entities.urls[].text` to be an absolute `http(s)` URL with a valid host. X documents the Article URL span's `text` as "the tagged text" (`ArticleCreateDraftContentStateBlocksDataUrls` in `https://api.x.com/2/openapi.json`), and X's URL tagging also tags URLs written without a scheme, such as `github.com/owner/repo`. One such span fails the whole Article. The 2026-12-06 Article's recorded references were both full `https://` URLs. Most likely; inferred, not observed.
2. `attach_media` requires the returned media keys to be unique and a subset of the cover and inline keys. An Article with more images (the 0.10 debit suggests roughly 20 media resources if media are billed like posts at USD 0.005 and the post and user were deduplicated after the parent call) has more chances to include media its `media_entities` do not list. Possible; inferred.
3. `cover_media` or a `media_entities` entry in a shape other than a media key string or object (for example `null`), or an empty `preview_text` or `title`. Unlikely.
4. The author join, duplicate JSON keys, a non-200 status outside the mapped set, content type and length checks, and DNS answer validation. Very unlikely: the same route and field set succeeded before, the post and author were returned six seconds earlier, the debit implies returned resources, and `api.x.com` currently resolves to global addresses only.

Proven to be excluded: missing keys and wrong types caught as exceptions (they give `unavailable-or-incomplete`), withheld data and response errors (`restricted-or-unresolved`), reading-view line length (a 192-code-point chunk escapes to at most 1,285 bytes per line, under the 2,048-byte bound), and the Article identity (the same identity logic accepted the same carrier in the `parent-media` call).

## Goals

- A helper call that ends `incomplete` names the check that failed, with an identifier from a closed list in the code, and nothing else.
- An Article whose URL entities include a span that is not a checkable absolute `http(s)` URL is still read, with that reference counted as unverified and never exposed.

## Non-Goals

- Keeping or printing any raw response, body text, entity text or URL on failure. The privacy invariant of the helper is unchanged.
- Relaxing media association, identity, author, structural or transport checks. Without evidence that they are too strict, they keep failing the whole call and now name themselves.
- Guessing a target for a scheme-less span (for example by adding `https://`). The projection only counts it.
- Making the follow-up paid call. It needs the user's spending decision under the summary policy.

## Requirements

- R1: Every `require` in `skills/summary/x_lookup.py` names a check identifier, and any identifier that is not in the helper's closed list is reported as `unlisted`.
- R2: When a call ends `incomplete`, the helper prints `incomplete:<check>` and nothing else. All other outcomes are printed as before. A non-200 status outside the mapped set is reported as `incomplete:http-status`.
- R3: In `article` mode, a URL entity whose `text` is a nonempty string but not an absolute `http` or `https` URL with a valid host, no userinfo and a default port is counted in `unverified_internal_urls` and in `unverified_internal_url_checks` under one of `scheme`, `characters`, `host`, `userinfo` or `port`. Its text appears in no output. A structurally malformed entity list (not an object of lists of objects, or a missing or empty `text`) still fails the call.
- R4: The offline tests cover R1–R3, including a projection that keeps canaries from the unverified text out of every output file and the terminal, and a scan that every check identifier passed in the helper is in the closed list. `python3 -B -m unittest discover -s tests -v` passes.
- R5: `skills/summary/x-source.md` describes the `incomplete:<check>` outcome, says to record the check identifier in the run record and treat it like `incomplete`, and describes the unverified reference fields.

## Decisions

- **D1: Carry the check identifier in the printed outcome, `incomplete:<check>`.** A separate diagnostic file was rejected: it adds a file with its own reading and cleanup rules, while the identifier is a fixed token that is as safe as the outcome itself. Callers that read only the outcome class still see the `incomplete` prefix. Revisit if a caller needs the outcome without a suffix.
- **D2: Validate the identifier against a closed list at raise time, not only by review.** A call site that passes anything else prints `unlisted`, so a later edit cannot leak content through the diagnostic. A test also scans the helper's source for identifiers outside the list.
- **D3: Count non-URL reference spans as unverified instead of failing the Article.** References are evidence only and are never fetched; the Article body and images are the content. Failing the body for one span discards the content without protecting anything, because the counted span is never output. Keeping structural failures fatal preserves fail-closed behavior for schema drift. Revisit if an unverified count turns out to hide a reference that changes the meaning of an Article.
- **D4: Do not relax `attach_media` or the cover and inline key checks now.** They protect visual evidence ownership, and there is no evidence that they are too strict. The diagnostic will show whether they fail.

## Risks

- A failure now discloses which check failed, for example that an Article has duplicate media keys. This is structural metadata of a response the user was entitled to read, and it contains no content.
- An Article with unverified references reports a smaller `internal_urls` list. The procedure already forbids claiming complete reference coverage when references are withheld; it now applies to unverified ones too.

## Observation

Expected effect: the next `article` call on the Article from the recorded run either succeeds with `unverified_internal_urls` above zero, confirming cause 1, or prints `incomplete:<check>` naming the remaining cause. Over later runs, no `incomplete` failure is recorded without a check identifier. Observe at the next approved Article read or by 2026-12-24, whichever comes first, and record the outcome in `decisions.md`.

## Implementation verification

**Executed offline.** `python3 -B -m unittest discover -s tests -v` passed 69 tests (65 before). No network call, credential lookup or live transport took part; DNS, TLS, the keyring and the HTTP response were test doubles.

- Fourteen damaged Article responses each printed exactly `incomplete:<check>` for the check they broke (duplicate, unrequested and malformed media, `null` cover, malformed media entity, empty title, body and preview, malformed URL entity list, author join and handle, empty creation time, conflicting Article identity) and left the scratch directory empty.
- The CLI entry printed only `incomplete:media-duplicate` with exit 1 and left no file. An unlisted or missing check name printed `incomplete:unlisted`. An unmapped HTTP status printed `incomplete:http-status`. A truncated transport body carried `body-length`.
- A source scan found every check name passed in the helper to be a string literal in `CHECKS` and every listed name in use.
- Twelve reference spans that are not checkable URLs (scheme-less text such as `github.com/...` and `NAME.md`, relative and `file:` paths, userinfo, control characters, bad escapes, bad hosts, bad and non-default ports) left the Article readable, were counted by reason, and appeared in neither `result.json`, `reading.jsonl` nor the terminal. A valid reference beside them was kept, and query or fragment references were still withheld. A malformed entity structure still failed as `incomplete:article-url-entities`. Classifier and reference-only modes still exposed no reference evidence.
- Existing tests that asserted a bare `incomplete` now assert the specific check, which confirms the mapping for classifier identity, wrapper ambiguity, author join, orphan media and credential echo.

**Not yet observed.** Which check failed for the recorded Article stays unknown until the next approved `article` call (see Observation).

## References

- Run records `2026-12-10-ambition-bottleneck-summary` and `2026-12-06-bookmark-check-x-api`
- [X API OpenAPI document](https://api.x.com/2/openapi.json), schema `ArticleCreateDraftContentStateBlocksDataUrls`
- [X API pricing](https://docs.x.com/x-api/getting-started/pricing): per-resource reads, deduplicated within a 24-hour UTC window
- [Original X API and Article proposal](2026-12-06-summary-x-api.md)
