# Change Proposal: Move the lines of a context note with one tested script

## Summary

`context-prune` moves dated lines out of a long note into an archive file or another note. Today an agent does this with its editing tool and must type every moved line again. This change adds one small Python script that moves the lines. The script checks that every line has arrived before it removes any line from the source. The agent still decides which lines move, and still writes the summaries and the heads of new files. What the user approves does not change.

## Problem

After approval, the procedure (`skills/context-prune/SKILL.md`, "4. Apply") lets an agent change an existing note only with the smallest edit that does it. It forbids writing a whole existing file back, because another session may have added a line in the meantime. An editing tool replaces text that the agent supplies. To remove 100 lines, the agent must therefore supply those 100 lines exactly, and supply them again to add them to the archive file.

That is not practical for the notes this skill is for. In its first three runs on real notes, one run moved 145 lines. In each run the agent wrote a new script for the occasion. Each script wrote the whole note back, which the procedure forbids. No line was lost, but three problems remain:

- **The safe steps depend on the agent.** Each new script must again compare the note, copy, check the arrival and remove the lines in the right order. Nothing tests it.
- **The scripts were stricter than the procedure.** They stopped at any change in the note. The procedure says that a line added at the end must be kept, and that the run goes on.
- **The arrival check works in one kind of shell only.** The Claude Code adapter has a long `awk` command for it. It needs `bash` or `zsh`, and `awk`. On Windows, PowerShell has neither by default.

Existing tools do not fill the gap:

- `sed` and `cmp` gave the right result on Linux. On Windows, the `sed` of Git Bash changed every CRLF line end of the file to LF, also on lines that stayed.
- A published tool that moves lines between files takes one range for each call. It removes the lines from the source before it writes the destination.
- The editing tools of the agent runtimes, and the note application's own command line, have no command that moves lines to another file.

## Goals

- A move of any number of lines needs no typed copy of them and no script written for the occasion.
- A stop at any point leaves every line in at least one file.
- A line that another session adds at the end during the run stays in the note.
- The move works in the same way on Linux, macOS and Windows, and from every agent runtime that can run Python.

The change serves four principles. A need is recorded before a mechanism is adopted. The smallest general form comes first. A shared note is read again just before it is changed. Code is kept in the repository, and the user's data in the notes.

## Non-Goals

- **Deciding which lines move.** The agent proposes this, and the user approves it.
- **Writing summaries or the heads of new files.** These are text that the agent writes and the user approves. A script that only moves lines cannot change text that the user wrote.
- **Checking the folder rules.** The agent still resolves each destination and checks it as "Path-boundary validation" says. The script does not read the configuration.
- **Undoing a move.** The moved lines are in the destination, and a second run finishes an interrupted one.
- **Moving lines for other skills.** `record` only appends lines. No other skill has a recorded need.

## How it works

The agent makes a byte copy of the note when it starts the draft. This copy is the snapshot. Line numbers in the draft are the line numbers of the snapshot, so a line that is added later does not shift them.

After approval, the agent writes a plan: a JSON file that names one source note, its snapshot, and each destination. Each destination has its line numbers, such as `12-40,55`, and the number of lines that the user approved for it. A line that is in no destination stays in the source. The plan and the snapshot are in a temporary folder, not in the notes.

For each source note, the steps are:

1. The agent creates the destination files that do not exist yet, each with its head and an empty timeline section.
2. The agent runs the script with `--dry-run`. The script does all checks that it can do without writing. It prints the number of lines for each destination and the number that stays.
3. The agent compares the whole note with the snapshot, as today, and adds the approved summary with its editing tool.
4. The agent runs the script. It repeats the checks, copies the lines to every destination, reads the destinations again, and then removes the lines from the source.

The summary comes before the move. If the run stops between the two, the note has its summary and still has all its lines. In the other order, it would have lost lines without a summary or a link to where they went.

The script compares only the timeline section with the snapshot, because step 3 has changed the text above it. It keeps everything outside that section as it finds it.

## Requirements

- **R1: Scope.** `skills/context-prune/move_lines.py` uses Python 3.10 or later and the standard library only. It changes only the timeline section of files that exist: `## Timeline`, or `## Archived Timeline` in an archive file. Every byte outside that section stays as it was.
- **R2: All checks come first.** The script writes nothing and gives the reason when one of these is true:
  - A file does not exist, or it does not have exactly one timeline section.
  - A destination is the source, or two destinations are the same file. Links are followed for this check.
  - A line number is outside the timeline section of the snapshot, names an empty line, or occurs twice in the plan.
  - The number of lines for a destination differs from the approved number in the plan.
  - An entry and the indented lines below it would not stay together, or an indented line has no entry above it.
  - The timeline section of the source does not begin with all lines of the snapshot's section, in the same order.
- **R3: Lines added at the end stay.** Lines that follow the snapshot's lines in the source are kept unchanged, and the script prints their number.
- **R4: Order.** No line is removed from the source until every destination has been written and read again. Each destination must then hold each of its lines at least as many times as the plan moves it there.
- **R5: A second run is safe.** The script adds an entry only until the destination's timeline section holds it as many times as the plan moves it. An entry is compared together with its indented lines, so the same indented line below another entry does not count. The same plan finishes an interrupted run. When the run was already complete, the script says so, changes nothing and reports success.
- **R6: Writing a file.** The script writes the new content to a temporary file in the same folder and then replaces the note with it. Just before that, it reads the note again and stops if it has changed since the last check. When the replacement fails, for example because another program has the file open on Windows, it tries a few more times. Then it stops, removes its temporary file and names the files that it has already written. The same plan can then be run again.
- **R7: Text.** The plan and the output are UTF-8 on every system. The text of a moved line does not change. It gets the line end of the file that receives it. All other lines keep their own line ends.
- **R8: Dry run.** `--dry-run` does the checks of R2, prints the same counts and writes nothing.
- **R9: Procedure.** `skills/context-prune/SKILL.md` uses the script for every move, also of one line, in the order of "How it works". The rule against writing a whole file back gets one exception, this script. The agent uses its editing tool for a move only when Python cannot run. A refusal by the script is not such a case: it is handled as the conflict or the error that it reports. The procedure stays at 3,500 words or fewer.
- **R10: Instructions.** The form of the plan and the command are in the script's own help text. The adapter in `.claude/skills/context-prune/SKILL.md` names the command, and its `awk` command is removed. The README lists the script.
- **R11: Tests.** Tests in `tests/` cover R1 to R8, with stops between the writes and with a file that changes during the run. Before the merge, the tests also pass on Windows. They include a CRLF file, a file name that is not ASCII, and a file that another program has open. The earlier real runs are repeated on copies, and the moved and kept lines are the same. The pull request says that macOS was not tested.
- **Metric:** scripts that an agent writes to move lines: one in each run → 0. Lines lost or changed by a move: 0 → 0. Both are counted from the run records.
- **Observation:** after three runs that use the script, or on 2027-01-31, whichever comes first. The user's decision record gets the observed effect.

## Decisions

- **D1: Use a Python script, not shell commands.** `sed`, `cmp` and `awk` need no new code. They are not available in every shell, and one of them changed line ends on Windows. The repository already has Python scripts with tests. Look at this again if a runtime that runs the skill has no Python.
- **D2: Use the script for every move, not only for large ones.** A limit, such as ten lines, would need two methods in the procedure and a reason for the number. One method is also used more often, so a fault shows earlier.
- **D3: Name the lines by their numbers in a snapshot.** A list of the lines' text would make the agent type them again. A hash of the note would fail whenever another session adds a line.
- **D4: Use one command for the copy and the removal.** Two commands would let the agent look at the result between them. They would also let it skip the check, or stop after the copy and leave the lines in both files.
- **D5: Use a JSON plan, not command arguments.** Arguments need no extra file. But a plan can name many destinations, and its paths do not depend on the quoting rules of each shell.
- **D6: Put the approved number of lines in the plan.** The dry run prints the numbers, and an agent could compare them with the draft. A wrong range would then pass when the agent does not compare.
- **D7: Add the summary before the move.** With the move first, the script could compare the whole note with the snapshot. But a stop between the two would leave a shortened note without its summary. The agent makes the full comparison just before it adds the summary.
- **D8: Leave the copies in place after a failure.** Removing them again is one more write that can fail. It could also remove a line that another session wrote.
- **D9: Keep the folder rules with the agent.** The script could read the configuration and enforce them. The rules would then be in two places, and the standard TOML reader needs Python 3.11.
- **D10: Stop when an entry would be split.** Moving single lines without this check is simpler. An indented line that stays behind would then belong to the entry above it, and nobody would notice.

## Risks

- **A short time without protection remains.** Another program can change a note between the last read and the replacement. That change would be lost. The time is much shorter than with an agent's own steps. No lock works across all the programs and devices that write to the notes.
- **The source can have its summary and all its lines.** This happens when another session changes an old line between steps 3 and 4. The script then refuses to move anything, and the agent reports a conflict. No line is lost, and the user is asked to approve a new draft.
- **An entry that the destination already held is not added again.** If the same entry was there before for another reason, one copy serves for both. The same rule applies today, and it is what makes a second run safe.
- **One script now writes whole notes.** A fault in it can damage more than a small edit can. The tests, the dry run and the order of R4 are the protection. The snapshot remains until the run ends.
