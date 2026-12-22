# Change Proposal: Close the gaps in what every session is told

## Summary

`AGENTS.md` gets five small corrections. It says which language the agent answers in, where a git worktree finds the configuration, which notes are read in full, that a skill starts from its runtime's adapter, and that a pull request carries no tool signature. The project settings of Claude Code turn that signature off, and the `record` adapter names the shell searches for a session without search tools. No skill procedure changes.

## Problem

A review of the instructions this repository loads in every session found no dated prompting to remove. It found rules that are missing, or that contradict each other.

- **The answer language is not set.** `language` covers only the notes. An agent that gets a request in English, or works on English files, answers in English although the user configured another language. The user has corrected this more than once. The correction was kept in one runtime's private memory, which other runtimes do not read.
- **A worktree has no configuration.** `luminary.local.toml` is git-ignored, so a new worktree does not have it. `AGENTS.md` then says to copy the example. Sessions instead look for the file and copy it from another checkout, and this has been recorded as friction many times. One copy had already drifted from its source.
- **Two sentences disagree about what is read in full.** Step 2 of "Every session" says `self.md` is the only such note. Step 3 then has the agent read `principles.md`, which is the larger of the two.
- **Nothing says where a skill starts.** The adapter holds the runtime's limits, such as which account to check and which notices to suppress. A session that opened the procedure directly missed both. After its context is compacted, a session may also keep only a summary of the steps while it still has writes to make.
- **A runtime's default breaks a rule.** Commits here carry no tool signature, but Claude Code adds one to commits and pull requests unless it is told not to. The rule does not mention pull requests at all.
- **The `record` adapter assumes tools a session may not have.** It names Grep and Glob. Some sessions have only a shell, while the adapters of `summary` and `bookmark-actions` already name a fallback.

This serves the principles of keeping one source for shared state, of keeping code in the repository and the user's data in the notes, and of keeping the general and minimal form.

## Goals

- The user reads answers in the configured language, whatever language the request or the files are in.
- Every worktree of a clone uses the same configuration.
- What `AGENTS.md` says about a session matches what a session does.
- A run of a skill knows its runtime's limits before its first write, also after its context is compacted.
- No commit or pull request in this repository carries a tool signature.

## Non-Goals

- **Instructions for one model.** Several runtimes and models read this repository. A line that only one model needs belongs in that user's own settings.
- **A limit on testing or checking.** No recorded need asks for one.
- **Shorter skill procedures.** Moving content that a run seldom needs out of `bookmark-actions` and `summary` is a separate change with its own risks.
- **A smaller `principles.md`.** It is the user's note, not part of the repository.

## Requirements

- **R1: Language.** The `language` field in `AGENTS.md` covers the notes and the answers to the user, questions and final reports included, even when the request or the files are in another language. The repository stays in English. The comment in `luminary.example.toml` agrees.
- **R2: Configuration in a worktree.** When a git worktree has no `luminary.local.toml`, the agent reads the one in the main checkout, the first path of `git worktree list --porcelain`, and does not copy it. Only when the main checkout has none either does it copy the example, fill it in and tell the user.
- **R3: Notes read in full.** `AGENTS.md` and `README.md` name `self.md` and `principles.md` as the only notes read in full every session.
- **R4: Skill entry.** `AGENTS.md` says to start a skill from the runtime's adapter when there is one, to read the adapter and then the procedure to their ends, and to read both again before the next write after the context has been compacted.
- **R5: No signature.** `AGENTS.md` extends the rule to pull request descriptions. `.claude/settings.json` empties the commit and pull request attribution and turns off the session link.
- **R6: Search fallback.** `.claude/skills/record/SKILL.md` names `grep -rnE` and `find` for a session without the Grep and Glob tools.
- **Observation:** by 2027-01-22, the author's decision record gets the counts of corrections about the answer language, sessions that copied the configuration into a worktree, skill runs that missed a rule of their adapter, and commits or pull requests with a tool signature. The expected count of each is zero.

## Decisions

- **D1: Read the main checkout's configuration.** Copying it into each worktree is what drifted. A setup hook that links the file works only for worktrees made by the tool that owns the hook. Revisit if a runtime that cannot read outside its worktree is used here.
- **D2: Put the language rule on the existing field.** A new key would let the notes and the answers differ, which nobody has asked for. Revisit when someone does.
- **D3: Turn the signature off in the project's settings.** The rule is the repository's, so it should not depend on each contributor's own settings. The sentence in `AGENTS.md` stays for the other runtimes.
- **D4: State the skill entry as a sentence, not a hook.** A hook would have to be written for each runtime. Revisit if a run misses its adapter again after this change.

## Risks

- `AGENTS.md` grows by about 600 bytes, which every session loads. Each addition replaces a repeated correction or search.
- Reading a skill again after compaction costs tokens, most for the longest procedures. It is limited to runs that still have something to write.
- A runtime that asks before reading outside its worktree asks for the main checkout's configuration too. The notes are outside the repository as well, so such a session already needs that permission.
- In a layout whose first worktree is a bare repository, there is no main checkout to read. The agent then falls back to copying the example, as today.

## Verification

On 2026-12-22 a fresh Claude Code session in a worktree without the configuration was asked in English, read-only, which configuration applies and which notes are read in full. It answered in the configured language, named the main checkout's file without copying it, and named both notes. Its permission mode did not let it open that file, which is the risk above. R4 and R6 were checked by reading only. The settings file parses, and its keys are those of the Claude Code settings reference. The offline tests pass, but none covers the instructions.
