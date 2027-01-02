# Change Proposal: Read a video's pinned comment as UTF-8 on every machine

## Summary

The Claude Code adapter of `summary` takes the uploader's pinned comment from `yt-dlp`'s `v.info.json` with a one-line Python command. The command runs with UTF-8 mode on (`-X utf8`), so it reads the JSON and writes `pinned.txt` as UTF-8 whatever the machine's locale is. A test runs the command exactly as the adapter writes it.

## Problem

- **The command reads the file in the locale's encoding.** It calls `open()` with no encoding, and Python then uses the locale's preferred encoding. `yt-dlp` writes `v.info.json` as UTF-8.
- **On a Windows machine the locale is an ANSI code page**, such as cp1252 or cp949, unless the system-wide UTF-8 option is on. There, any comment or title with a character outside ASCII stops the command with `UnicodeDecodeError`, or decodes it into the wrong characters without an error. On 2026-12-26 a Windows machine with code page cp949 failed on the first public video tried.
- **The output has the same dependence.** `print()` to a redirected file uses the locale's encoding too, so a pinned comment in another script, or with an emoji, cannot be written even when the input is read.
- **A failure reads as an absence.** The redirect leaves an empty `pinned.txt`, and the adapter says an empty file means there is no pinned comment. A run that does not check the exit status records the video as having none.
- **No test covers the adapter's commands.** The 86 offline tests cover the scripts, not the commands written into procedures and adapters.

## Goals

- The pinned-comment command reads and writes UTF-8 on Linux, macOS and Windows, whatever the locale.
- A change to the command that breaks this fails a test.

## Non-Goals

- **Other commands of the adapter.** `yt-dlp` and `w3m` choose their own output encoding, and the `awk` step reads bytes. No run has recorded a failure in them.
- **The Linux-only X helper's tests on Windows.** `x_lookup.py` requires Linux Secret Service and a session bus by design, and its tests call `os.getuid`. They fail on Windows before and after this change.
- **Setting UTF-8 mode on the user's machine.** That is a setting of the machine, and the command should not depend on it.

## Requirements

- **R1: UTF-8 mode.** The pinned-comment command in `.claude/skills/summary/SKILL.md` starts `python3 -I -X utf8 -c`. Nothing else in it changes. `-X utf8` takes effect under `-I`, which ignores the `PYTHONUTF8` environment variable.
- **R2: A test of the command as written.** `tests/test_summary_adapter_commands.py` takes the one `python3` command in the adapter that reads `v.info.json`, runs it on a fixture whose pinned comment and title hold Hangul, accented Latin letters and an emoji, and checks that `pinned.txt` holds exactly the uploader's pinned comment as UTF-8. It also runs it under a locale whose encoding is not UTF-8 when the machine has one: the default code page on Windows, an installed non-UTF-8 locale elsewhere, and skips that case with the reason otherwise. Two more cases check that a file with no pinned uploader comment, and one with no `comments` key, give an empty file and exit 0.
- **Principle:** the repository is the same for every user and every machine; what a procedure or an adapter tells the agent to run works on each platform a runtime runs on.
- **Metric:** video summaries whose pinned-comment step fails or reads an empty file from a failed command. Expected: 0.
- **Observation:** after three video summaries on a Windows machine or on 2027-01-26, whichever comes first, the author's decision record gets the observed effect. If there were no such runs, the record says so.

## Decisions

- **D1: `-X utf8`, not `open(..., encoding="utf-8")` and `sys.stdout.reconfigure(...)`.** One flag fixes both the input and the output and keeps the command on one short line. The explicit calls would make the one-liner longer and easier to break when it is next edited.
- **D2: Test the command by reading it out of the adapter.** A copy of the command in the test would pass while the adapter drifted. The test fails if the adapter holds no such command, or more than one.

## Risks

- **A Python older than 3.7 does not know `-X utf8`.** It ignores an unknown `-X` option, so the command behaves as before. The repository's scripts already require Python 3.10 or later.
- **The test's locale case is skipped on a Linux machine with only UTF-8 locales installed.** The case without a locale change still runs there, and passes before and after the change; the failure is reproduced only where a non-UTF-8 encoding is available, such as a Windows machine.

## Verification

On a Windows 11 machine with code page cp949 and Python 3.13.5, before the change both UTF-8 cases of the new test failed with `UnicodeDecodeError: 'cp949' codec can't decode byte`, and after it all four cases passed. A real `yt-dlp` 2026.12.12 download of a public video's comments was read by the changed command.

## References

- Change proposal format: <https://github.com/josephjang/change-proposal>
- `docs/changes/2026-11-28-summary-video-description.md`: the description and pinned-comment step.
- Python's UTF-8 mode: <https://docs.python.org/3/library/os.html#utf8-mode>
