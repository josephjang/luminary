---
type: policy
skill: summary
updated: YYYY-MM-DD
---
# summary policy

<!-- Your rules for the summary skill, at <area>/policies/summary.md, in the configured language.
     The procedure (skills/summary/SKILL.md) is the same for every user; this note is yours.
     The procedure reads every heading below. Keep the "##" headings in English; change the values.
     A summary run never writes this note. It changes on your word, after the correction that showed
     the need is in a feedback note. -->

## Sources

<!-- X linked content: yes reads the public post and actual attached images, and summarizes each
     directly linked article separately, both on direct X input and when selected as a bookmark.
     no (also when absent) retains text-only reading. It does not authorize recursive crawling,
     private content or other posts. -->

- X linked content: no
- X Articles: no
- X API: no
- X API expected allowance per run (USD):
- X API processing permission evidence:

<!-- X Articles requires X linked content. It allows one-hop classification of a direct
     author status link or typed quote and separate reading of a confirmed Article.
     X API requires explicit authority for estimated spend, a finite positive decimal
     allowance and current private evidence of permitted use. Identify the approved app
     purpose, processing destination and text/vision use, retention conditions and the
     provenance of that permission here or by reference to a private operator record.
     Keep credentials in the OS keyring. An omitted allowance or permission leaves paid
     reads disabled. The allowance is an expected-cost threshold; actual charges can lag. -->

## Formats

<!-- One "###" heading per format, named by you. For each source the first format whose "Applies to" fits is used.
     A source that no format fits is not summarized by this skill. A format whose name, "Applies to" or section
     headings still hold the "<...>" placeholders below counts as none, and a run stops until you replace them.

     Under a format:
     - Applies to: the kinds of source, in your words.
     - Title: how the summary's title line is built.
     - Empty value: what a section says when the source has nothing for it. A section may give its own,
       as an "Empty value:" line under its heading.
     - For the user: the heading of the part that says what the source means for you. The agent writes that part
       from your notes, after the summary, and marks it as its own reading.
     - Wording: rules for every sentence.
     - Sections: one "####" heading per section, in order. The heading is printed as you write it. The lines under
       it tell the agent what the section holds and how much; they are never printed. A line that turns on
       how many points there are counts the points of that section.
     The wording rules bind the summary, not the part for you.

     Whatever the lines say, a summary holds only what its source says. A line that asks for more than the source
     has (a minimum number, a figure, a time frame) is reported in the answer, not filled. -->

### <name>

- Applies to: <for example: release notes, technical articles, talks>
- Title: <for example: <subject> - <kind of document or publisher>>
- Empty value: <for example: none>
- For the user: <for example: What this means for me>
- Wording:
  - <for example: short sentences; names of products and commands as the source writes them>

#### <heading of the first section>

- <what it holds, how long>

#### <heading of the second section>

- Empty value: <this section's own, when it differs from the format's>
- <what it holds, in what order, how much detail>

## Save

<!-- Where a summary is kept as a note. "Folder: none" means the summary is given in the chat only.
     With a folder (a path under your notes root), every summary becomes a new note there. The agent finds a note
     again by the source's address (a page's, or a file's path) and by the names of its subject, and never writes
     a second note for a source whose earlier summary it found. A text you paste is saved with the address your
     request gives, or with the address key left empty when it gives none; a second paste of the same text then
     makes a second note. When the file name is already taken by another note, the new
     note gets the next free suffix, and the answer names the note that held the name.
     File name and Fields say how the note is named and which frontmatter keys it gets. Name the key that holds
     the source's address (a file's path, for a file), the one for its published date and the one for the date it
     was read. A note counts as an earlier summary of a source when the address key holds that source's address;
     with no address key named here, nothing is saved.
     Write the folder's path alone on its line. -->

- Folder: none
- File name: <for example: <published date> <title>>
- Fields: <for example: url is the source's address, date its published date, created the date it was read>
