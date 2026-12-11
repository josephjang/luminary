# Change Proposal: Identify an X Article whose carrier has the author's own words before the link

## Summary

The X Post Lookup helper finds a carrier's Article ID only when the carrier's whole default text is the Article link, because the returned Article object has no ID of its own. A carrier whose author wrote text before the link therefore fails every mode that needs the Article identity (`parent-refs` and `parent-media` with `articles`, `classify`, `article-refs`, `article`) with `incomplete:article-identity`. That failure comes after a billed response. When the response attaches an Article object, also accept the final token of the default text as the wrapper, and only when no other Article is linked in the same text. Every other identity check stays as strict as before.

## Problem

The run record `2026-12-11-ubereng-x-summary` asked `x_lookup.py parent-media <carrier> articles` for a public post. The call printed a bare `incomplete`, exited 1, and the account credit fell by USD 0.01. The public oEmbed for that post shows two paragraphs of the author's text followed by one `t.co` link. That link redirects to a canonical `x.com/i/article/<id>` address, and the post's public page marks the post itself as an Article. The parent read was lost, so the Article could not be scheduled either. This change serves the principles of changing a mechanism only from a recorded need, failing closed when an Article's identity is uncertain, and observing its effect after adoption.

The cause follows from the helper code alone; no raw response is needed. `article_id` takes the identity from an explicit `article.id` or from `wrapper_article_ids`. The Article object carries no ID (recorded in the trial for `2026-12-06-summary-x-api`), so only the wrapper path can succeed. `wrapper_article_ids` compares the URL entities with the whole stripped default text, and with any author text before the link nothing matches. The identity set is empty and `require(len(identities) == 1, "article-identity")` fails. A fixture with that shape reproduces the outcome offline: `incomplete` on main and `incomplete:article-identity` with the failure check names from `2026-12-10-x-article-failure-check`. The fixture fails the same way in `classify` and `article` mode, so the Article could not be read through the API by any route.

The earlier successes fit this explanation. Both recorded carriers whose Article identity was established (`2026-12-06-bookmark-check-x-api` and the parent read in `2026-12-10-ambition-bottleneck-summary`) had default text that was only the Article link. The `article` failures of 2026-12-10 had such a carrier as well, so they come from another check; that change's diagnostic still applies to them.

The rule was strict on purpose. The 2026-12-06 review (`2026-12-06-summary-x-api`, verification item 12) made an incidental body link supply no Article identity, so that a link to some other Article could not name the carrier's own. That concern still holds for a link inside the author's words. It does not hold for the final token of a carrier that the response marks with an Article object, when no other Article is linked: that is where the link to the carrier's own Article sits.

## Goals

- A carrier whose response attaches an Article object, and whose default text ends with a URL entity that maps only to a canonical Article URL, yields that Article ID in every mode, with no other Article linked in the same text.
- The same response gives the same identity in every mode, because every mode receives the default text and its URL entities.

## Non-Goals

- Accepting a link inside the author's words, a link followed by more text or punctuation, or a long-form body as identity evidence. Classifier and Article modes do not request long forms, so identity stays derived from the default text only.
- Changing the ordinary-post hold in `classify`. Without an Article object, a final Article link still settles nothing, as before.
- Making the parent read succeed without an Article identity when `articles` is requested. The read stays fail-closed and now names its check.
- Making a paid call to confirm the fix. It needs the user's spending decision under the summary policy.

## Requirements

- R1: In `article_id`, the wrapper is the whole stripped default text or its final whitespace-delimited token. That token must equal a URL entity's `url` or `expanded_url` exactly.
- R2: When the wrapper is a final token and not the whole text, every Article that a URL entity of the post links to, in any spelling (`http` or `https`, an X or Twitter host with or without `www.` or `mobile.`, any letter case in the path, with or without a query or fragment), and every such Article address written in the default text must be the wrapper's identity, or the call fails as `incomplete:article-wrapper`. The wrapper's own identity still comes only from a canonical Article URL. A wrapper alias with more than one target fails as before. An explicit `article.id` that disagrees fails as `incomplete:article-identity`.
- R3: `wrapper_article_ids` without the Article object (the ordinary-post hold in `classify`) keeps its whole-text rule.
- R4: Offline tests cover a carrier with commentary in all five identity modes, final-token strictness (trailing punctuation, trailing text, prefix aliases), another Article in the author's words (as a canonical, share, fragment or plain `http` link, or as an address written without an entity), an ambiguous alias, a disagreeing explicit ID, a competing non-Article link and the unchanged ordinary consumer. `python3 -B -m unittest discover -s tests -v` passes.
- R5: `skills/summary/x-source.md` states the wrapper rule.

## Decisions

- **D1: Accept the final token, not any link in the text.** A carrier's own Article link is the last token of its default text in every case observed (the two link-only carriers and the oEmbed text of the failing one). Accepting any position would bring back the incidental-link risk that the 2026-12-06 review closed. Revisit if a carrier whose own Article link is not last is recorded.
- **D2: Refuse when another Article is linked anywhere in the text.** A second Article leaves open which one the carrier holds. Refusing costs one named failure on a rare shape; guessing could summarize the wrong Article under the carrier's identity.
- **D3: Require the Article object for the final-token rule.** The object is the provider's statement that the post carries an Article. Without it the post is ordinary, and a final Article link is an ordinary link, as the existing classifier test requires.

## Risks

- A carrier whose final link points to a different Article than the one it holds, with its own Article not linked at all, would be identified wrongly. No such carrier is known, and in the observed carriers the provider puts the carrier's own link in the text. The child read applies the same rule, so it would not catch this case; the Article's title and body in the summary are the remaining check.
- A carrier with a long-form body may truncate its default text before the Article link. Its identity still fails as `incomplete:article-identity`.

## Observation

Expected effect: the next approved `parent-media ... articles` or `article` read of a carrier with the author's own words returns `ok` with the Article ID, or names another check. Observe at that read or by 2026-12-24, whichever comes first, and record the outcome in `decisions.md`.

## Implementation verification

**Executed offline.** `python3 -B -m unittest discover -s tests -v` passed 71 tests (69 before). No network call, credential lookup or live transport took part.

- Before the fix, a fixture shaped like the failing carrier (two paragraphs, a final `t.co` alias mapped to a canonical Article URL, an Article object without ID, no attachments) gave `incomplete` on main and `incomplete:article-identity` with the 2026-12-10 change, in `parent-media ... articles`, `classify` and `article`. After the fix all three gave `ok` with the Article ID.
- Three carrier texts (two paragraphs and an alias, an alias followed by whitespace, a final expanded canonical literal) gave the Article ID in `classify`, `article-refs` and `article`, and as `carrier_article_id` in `parent-refs` and `parent-media`, with the parent text unchanged.
- Another Article in the author's words, before or beside the final alias, gave `incomplete:article-wrapper`, also when linked with a share query, a fragment, plain `http`, a Twitter or `mobile.` host or a capitalised path, or written in the text as an address with no entity. A share link or written address of the carrier's own Article, or a look-alike host such as `notx.com`, did not prevent identification. A final alias with trailing punctuation or trailing text, or a final token that is only an alias prefix, gave `incomplete:article-identity`. An alias with a second target gave `incomplete:article-wrapper` in Article modes and `incomplete:url-alias-conflict` in the parent read, which checks aliases first. A disagreeing explicit ID gave `incomplete:article-identity`. A non-Article link in the author's words did not prevent identification.
- The two earlier tests that used a final alias as an incidental link now place it inside the text and still fail as before. Without an Article object, a final Article link still classified as ordinary.

**Not yet observed.** Whether the provider's default text for the failing carrier matches its oEmbed text, and whether its parent read passes the remaining checks, stays unknown until the next approved paid read (see Observation).

## References

- Run records `2026-12-11-ubereng-x-summary`, `2026-12-10-ambition-bottleneck-summary` and `2026-12-06-bookmark-check-x-api`
- [Failure check names](2026-12-10-x-article-failure-check.md)
- [Original X API and Article proposal](2026-12-06-summary-x-api.md), verification item 12
