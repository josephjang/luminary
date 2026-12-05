# Change Proposal: Read public X posts through oEmbed

## Summary

The summary skill recognizes a single X post by its numeric post ID and reads the public representation returned by X's documented oEmbed endpoint. A caller such as bookmark-actions uses the same reader and source identity. Incomplete or unavailable posts remain incomplete or unavailable; a successful HTTP response is not a successful reading by itself.

## Problem

In a manual bookmark run on 2026-12-05, two X posts failed to read: one returned a sign-in page and the other redirected to the same post with a different spelling of its author handle. The diagnosis run on the same date tested the official oEmbed endpoint against both: one returned post text without a visible truncation indicator; the other visibly cut the text short. Direct HTML fetching and host/path equality alone are insufficient for this source type.

The recorded need and the user's approval serve the principles of using a recorded need to extend a mechanism (P2), keeping the extension small and generic (P8), and verifying claims against their primary source (P14).

## Goals

- Read the author's own publicly available post text without requiring an X token or browser session.
- Treat the same individual post as one source across handle changes, known X/Twitter hosts, and sharing parameters, including when looking for an earlier summary or verifying a bookmark result.
- Preserve the distinction between complete text, partial text and an unread source, and keep the linked document, thread and media outside the read unless separately given.

## Non-Goals

- Access to protected, deleted or login-only content, paid API integration, or new credentials.
- Scraping unofficial services, rendering scripts returned in an embed, retrieving linked articles or other posts in a thread, or modifying the user's saved URL.
- Changing the summary formats, bookmark policy, selection budget, or introducing a standalone program.

## Requirements

- **R1: Source identity.** Recognize only individual status URLs on the exact public X or Twitter hosts (including their www variants), with a numeric post ID. Other paths and hosts retain the existing rules. Look up and compare summaries and ledger rows by that ID, with the same host and path validation on every hit, rather than by the handle. Restrict retrieval to the configured note address field and the ledger's source column, then check frontmatter and summary-table eligibility. For stored note addresses and ledger sources that omit the scheme, prepend HTTPS to a comparison copy before validation, including the repeated Save search. Preserve stored addresses; request and response URLs still require HTTP(S). The original given address stays in the note.
- **R2: Public reader.** For a recognized post, request its normalized public address using X's official oEmbed endpoint with scripts and the previous conversation omitted. Send no credential, tracking query, user information or bookmark context. Accept only a successful JSON response whose URL and post attribution identify that exact post, and extract the author's text rather than widget markup, metadata or another reader's account. Do not follow arbitrary redirects or fetch links or media found in the response.
- **R3: Completeness.** Reject an empty or mismatched response. Visible truncation, an indication that text is missing, or other unresolved uncertainty about the requested text is partial. Attribute and date the post only from its response; disclose the text-only read and any material that was not read. A partial oEmbed response in either Judge or the summary skill's independent reading is held as `deferred`, `held: partial`, with only the not-done marker. When the summary skill returns `partial`, it stops before Recall or Save: no summary note is reserved, created or replaced, and this status takes precedence over earlier-note reuse or an authorized `replace`. Direct summary requests retain the existing procedure for partial texts.
- **R4: Preserve the caller.** Both Judge and the summary skill's own reading use the same source-reader rules; a whole checked result or an actual review alone can lead to success. Preserve the existing tag-only write and recovery rules.

## Decisions

- **D1: Official oEmbed first.** The endpoint supplies the author's public text without authentication. Its markup and completeness limits are accepted; a paid full-text API is a later choice only if the remaining failures warrant it.
- **D2: Narrow identity exception.** The numeric ID is used only for recognized individual post URLs, not for arbitrary redirects from other sites or paths. The service URL used to retrieve an embed is a representation of that post, not a new source or a replacement address.
- **D3: Prose procedure and adapter.** The skill defines the representation and identity rules; the Claude adapter maps those rules to curl and a local parser. No script or dependency is adopted.

## Risks

A public embed can truncate text or omit media, and X may change its response markup. Treat evident omissions as partial or unread, not as a basis for claiming the post was read in full. A text-only read says nothing about attached media or linked documents. An absence of truncation marks is not proof of completeness independently of the returned representation.

Expected effect: reduce login-wall and handle-redirect failures for public individual posts while producing zero success markers on visibly truncated or mismatched responses. Observe on the first ten X bookmark attempts or 2026-12-19, whichever comes first; report complete, partial and unread outcomes separately, and whether an added authorized reading path is warranted.

## References

- Run records dated 2026-12-05: manual bookmark processing, X source reader diagnosis.
- [X oEmbed API](https://docs.x.com/x-for-websites/oembed-api)
- [X post lookup](https://docs.x.com/x-api/posts/lookup/introduction)
- [Summary skill proposal](2026-11-27-summary-skill.md)
- [Bookmark actions proposal](2026-12-05-bookmark-actions.md)
