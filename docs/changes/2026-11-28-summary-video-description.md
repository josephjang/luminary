# Change Proposal: Read a video's description and its uploader's pinned comment with its transcript

## Summary

A `summary` run on a video reads the video's description and the comment its uploader pinned, as well as its transcript, as part of the same source. Names in the summary follow the uploader's spelling where it differs from the transcript's, because an automatic transcript writes names by their sound. The addresses in the uploader's text are kept as passages but not fetched, as the links of any source are.

## Problem

The first `summary` run on a video summarized a video that introduces eleven code repositories one after another. The only text read was the automatic transcript, and it wrote the repositories' names as they sound: one was given in a phonetic spelling, and another came out as a different word. The summary had to keep those spellings, since the procedure copies names as the source writes them. For a video that lists repositories, the name is what the reader uses to find each one, so the summary lost most of its use. The author corrected the run; the correction is in the author's feedback notes.

The video's description, which `yt-dlp` gives from the same page, wrote some names correctly and listed the chapters, one for each repository. The comment the uploader pinned under the video gave every repository's name and address. The procedure read neither: the source of a video was its transcript alone. The author corrected the summary twice more: for the missing links, and to name each repository as its address does.

## Goals

- Names in a video's summary are the names the uploader wrote, when the uploader wrote them.
- The source of a video stays one source, from one address.

## Non-Goals

- **Following the description's links.** They point at other pages; a page the source links to is another source, read only when the user gives it.
- **Other comments.** Only the comment the uploader wrote and pinned is read; comments by others are not the uploader's text.
- **Naming from addresses.** Writing a repository's name as its address writes it is a wording rule of the user's format, not of the procedure.
- **Formats.** How a roundup of repositories is laid out is the user's policy, not the procedure.

## Requirements

- **R1.** For a video at an address, the source is its transcript, its description and its uploader's pinned comment. Their passages count as the transcript's do in the points and the check.
- **R2.** When the transcript and the uploader's text write a name differently, the summary writes it as the uploader's text does. A name only the transcript gives stays as the transcript writes it, and the answer says the transcript's names may differ from the real ones.
- **R3.** Addresses in the uploader's text are copied as passages and not fetched.
- **R4.** When the description or the pinned comment cannot be had, the run goes on without it and says so.
- **R5.** The Claude Code adapter gets the description with `yt-dlp --print description`, separately from the identity lines so that the playlist check by line count still holds, and the pinned comment from the top comments that `yt-dlp --write-comments` saves, taking the one both pinned and written by the uploader.
- **Metric:** video runs whose names the user corrects. Expected: none caused by the transcript's spelling.
- **Observation:** at the summary skill's observation date (2026-12-25) or after five video runs, whichever comes first.

## Decisions

- **D1: The description and the pinned comment are the same source.** Both are the uploader's text on the video's own page, read from the same address. Treating it as another source was rejected: it would need a second request for every video and would leave the names wrong by default.
  - *Revisit when* a description's text contradicts the talk on a point other than a name; the procedure then needs a rule for which one the summary follows.

## Risks

- **A description that advertises rather than describes.** Its text is data like the transcript's; what it tells its reader to do is a point, and text aimed at an assistant is never followed.
- **A description that names a thing the talk does not.** The summary is built from the points, and a name enters only with a point that rests on a passage.

## References

- `docs/changes/2026-11-27-summary-skill.md`: the skill this changes (R3, R6, R12).
