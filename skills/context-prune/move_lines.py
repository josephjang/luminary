#!/usr/bin/env python3
"""Move lines of a context note's timeline into other notes, and check that they arrived.

  move_lines.py <plan.json> [--dry-run]

The plan is a UTF-8 JSON file for one source note:

  {
    "source": "/notes/Projects/alpha.md",
    "snapshot": "/tmp/alpha-snapshot.md",
    "moves": [
      {"to": "/notes/Archive/Projects/alpha-archive.md", "lines": "12-40,55", "count": 30}
    ]
  }

snapshot is a byte copy of the source, made before the draft. lines are line numbers of the snapshot, counted from 1.
count is the number of lines that the user approved for that file. Every path is absolute. A line that no move names
stays in the source.

Every file must exist and have one timeline section: "## Timeline", or "## Archived Timeline" in an archive file. The
script changes nothing outside that section. An entry is a line that is not indented, with the indented lines below it.
An entry moves as a whole. Empty lines are not counted and stay where they are.

All checks come before the first write. The script then adds the lines to every destination, reads the destinations
again, and removes the lines from the source last. Lines that were added at the end of the source after the snapshot
stay. --dry-run does the checks and writes nothing.

When the script stops, it prints the reason to stderr and exits with 1. Every line is then still in the source. Run the
same plan again after the cause is gone: what has already arrived is not added twice. A plan that was already completed
exits with 0. A wrong command line exits with 2.
The rules are explained in docs/changes/2027-01-02-context-prune-move-lines.md.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import tempfile
import time
from collections import Counter

HEADING = re.compile(rb"## (?:Archived )?Timeline[ \t]*")
NEXT_SECTION = re.compile(rb"#{1,2}(?:[ \t]|$)")
FENCE = re.compile(rb" {0,3}(`{3,}(?!.*`)|~{3,})(.*)")
RANGE = re.compile(r"([0-9]+)(?:-([0-9]+))?")
RETRY_WAITS = (0.2, 0.5, 1.0, 2.0)  # seconds between attempts to replace a file that is in use


class Stop(Exception):
    """The reason why nothing more is written."""


def text_of(line: bytes) -> bytes:
    """A line without its line end."""
    if line.endswith(b"\n"):
        line = line[:-1]
        if line.endswith(b"\r"):
            line = line[:-1]
    return line


def is_blank(line: bytes) -> bool:
    return not line.strip()


class Note:
    """The bytes of one file, and where its timeline section is."""

    def __init__(self, path: str):
        self.path = path
        try:
            with open(path, "rb") as file:
                self.data = file.read()
        except OSError as error:
            raise Stop(f"cannot read {path}: {error.strerror}") from error
        self.lines = re.findall(rb"[^\n]*\n|[^\n]+", self.data)
        headings, ends, fence = [], [], None
        for index, line in enumerate(self.lines):
            text = text_of(line)
            mark = FENCE.fullmatch(text)
            if fence:
                if mark and mark[1].startswith(fence) and is_blank(mark[2]):
                    fence = None
            elif mark:
                fence = mark[1]
            elif HEADING.fullmatch(text):
                headings.append(index)
                ends.append(index)
            elif NEXT_SECTION.match(text):
                ends.append(index)
        if len(headings) != 1:
            raise Stop(f"{path} has {len(headings)} timeline sections, and it must have exactly one")
        self.heading = headings[0]
        self.start = self.heading + 1
        self.end = next((index for index in ends if index > self.heading), len(self.lines))
        self.body = [text_of(line) for line in self.lines[self.start : self.end]]

    def line_end(self) -> bytes:
        for line in (self.lines[self.heading], self.lines[0]):
            if line.endswith(b"\n"):
                return line[len(text_of(line)) :]
        return b"\n"


def without_blank_end(body: list[bytes]) -> list[bytes]:
    end = len(body)
    while end and is_blank(body[end - 1]):
        end -= 1
    return body[:end]


def entries(body: list[bytes]) -> list[list[int]]:
    """The positions of the lines of each entry. Empty lines belong to none."""
    found: list[list[int]] = []
    for index, line in enumerate(body):
        if is_blank(line):
            continue
        if found and line[:1] in (b" ", b"\t"):
            found[-1].append(index)
        else:
            found.append([index])
    return found


def entry_texts(body: list[bytes]) -> list[tuple[bytes, ...]]:
    return [tuple(body[index] for index in entry) for entry in entries(body)]


def read_plan(path: str) -> dict:
    try:
        with open(path, encoding="utf-8-sig") as file:
            plan = json.load(file)
    except OSError as error:
        raise Stop(f"cannot read the plan {path}: {error.strerror}") from error
    except ValueError as error:
        raise Stop(f"the plan {path} is not UTF-8 JSON: {error}") from error
    if not isinstance(plan, dict) or set(plan) != {"source", "snapshot", "moves"}:
        raise Stop("the plan must have exactly the keys source, snapshot and moves")
    if not isinstance(plan["moves"], list) or not plan["moves"]:
        raise Stop("moves must be a list with at least one move")
    for move in plan["moves"]:
        if not isinstance(move, dict) or set(move) != {"to", "lines", "count"}:
            raise Stop("each move must have exactly the keys to, lines and count")
        if not isinstance(move["lines"], str) or type(move["count"]) is not int:
            raise Stop("lines must be a text such as 12-40,55, and count a whole number")
    for name in (plan["source"], plan["snapshot"], *(move["to"] for move in plan["moves"])):
        if not isinstance(name, str) or not os.path.isabs(name):
            raise Stop(f"every path in the plan must be absolute: {name!r}")
        if not os.path.isfile(name):
            raise Stop(f"{name} does not exist or is not a file")
    return plan


def check_different_files(plan: dict) -> None:
    names = [plan["source"], plan["snapshot"], *(move["to"] for move in plan["moves"])]
    for index, name in enumerate(names):
        for other in names[:index]:
            if os.path.samefile(name, other):
                raise Stop(f"the plan names one file twice: {other} and {name}")


def line_numbers(text: str) -> list[int]:
    numbers: list[int] = []
    for part in text.split(","):
        match = RANGE.fullmatch(part.strip())
        if not match:
            raise Stop(f"cannot read the line numbers {part.strip()!r}")
        first = int(match[1])
        last = int(match[2] or first)
        if last < first or last - first > 1_000_000:
            raise Stop(f"the line range {part.strip()} is not valid")
        numbers.extend(range(first, last + 1))
    return numbers


def assign(plan: dict, snapshot: Note) -> dict[int, int]:
    """Which move each line goes to, by the position of the line in the snapshot's section."""
    target: dict[int, int] = {}
    for index, move in enumerate(plan["moves"]):
        numbers = line_numbers(move["lines"])
        if len(numbers) != move["count"]:
            raise Stop(f"{move['to']}: the plan names {len(numbers)} lines, and {move['count']} are approved")
        for number in numbers:
            position = number - 1 - snapshot.start
            if not 0 <= position < len(snapshot.body):
                raise Stop(f"line {number} is not in the timeline section of the snapshot")
            if is_blank(snapshot.body[position]):
                raise Stop(f"line {number} of the snapshot is empty")
            if position in target:
                raise Stop(f"line {number} is in the plan twice")
            target[position] = index
    return target


def check_entries(body: list[bytes], target: dict[int, int], start: int) -> None:
    for entry in entries(body):
        places = {target.get(position) for position in entry}
        if len(places) > 1:
            raise Stop(f"the entry at line {start + entry[0] + 1} of the source would be split from its indented lines")
        if places != {None} and body[entry[0]][:1] in (b" ", b"\t"):
            raise Stop(f"line {start + entry[0] + 1} of the source is indented and has no entry above it")


class Move:
    """A checked plan: what goes where, and what the source holds now."""

    def __init__(self, plan: dict):
        self.plan = plan
        check_different_files(plan)
        snapshot = Note(plan["snapshot"])
        self.target = assign(plan, snapshot)
        self.old = without_blank_end(snapshot.body)
        self.wanted: list[list[tuple[bytes, ...]]] = [[] for _ in plan["moves"]]
        for entry in entries(self.old):
            if entry[0] in self.target:
                self.wanted[self.target[entry[0]]].append(tuple(self.old[position] for position in entry))
        self.stays = sum(not is_blank(line) for line in self.old) - len(self.target)
        self.destinations = [Note(move["to"]) for move in plan["moves"]]
        self.read_source()

    def read_source(self) -> None:
        """Compare the source as it is now with the snapshot."""
        self.source = Note(self.plan["source"])
        body = self.source.body
        self.complete = False
        if body[: len(self.old)] == self.old:
            check_entries(body, self.target, self.source.start)
            added = body[len(self.old) :]
        else:
            kept = without_blank_end([line for index, line in enumerate(self.old) if index not in self.target])
            added = body[len(kept) :]
            moved = {self.old[index] for index in self.target}
            self.complete = (
                body[: len(kept)] == kept and not moved.intersection(added) and not any(self.missing_everywhere())
            )
            if not self.complete:
                raise Stop(f"the timeline of {self.source.path} no longer begins with the lines of the snapshot")
        self.added = sum(not is_blank(line) for line in added)

    def missing(self, index: int) -> list[tuple[bytes, ...]]:
        """The entries that the destination does not hold as many times as they are moved there."""
        have = Counter(entry_texts(self.destinations[index].body))
        seen: Counter = Counter()
        result = []
        for entry in self.wanted[index]:
            seen[entry] += 1
            if seen[entry] > have[entry]:
                result.append(entry)
        return result

    def missing_everywhere(self) -> list[list[tuple[bytes, ...]]]:
        return [self.missing(index) for index in range(len(self.wanted))]


def with_entries(note: Note, new: list[tuple[bytes, ...]]) -> bytes:
    """The file with the entries added at the end of its timeline section."""
    end = note.line_end()
    added = [line + end for entry in new for line in entry]
    content = without_blank_end(note.body)
    lines = list(note.lines)
    at = note.start + len(content)
    if not content:
        if note.end == len(lines):
            at = note.end
        elif note.body:  # keep an empty line on both sides, before the next section
            added.insert(0, end)
    if not lines[at - 1].endswith(b"\n"):
        lines[at - 1] += end
    return b"".join(lines[:at] + added + lines[at:])


def without_lines(note: Note, target: dict[int, int]) -> bytes:
    return b"".join(line for index, line in enumerate(note.lines) if index - note.start not in target)


def sync_folder(folder: str) -> None:
    """Make the replacement last through a power failure, where the system can do that."""
    if os.name != "posix":
        return
    try:
        handle = os.open(folder, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(handle)
    except OSError:
        pass
    finally:
        os.close(handle)


def replace_file(note: Note, data: bytes) -> None:
    """Replace the file with the new bytes, unless it has changed since it was read."""
    path = os.path.realpath(note.path)
    folder = os.path.dirname(path)
    temporary = None
    try:
        handle, temporary = tempfile.mkstemp(prefix=".move-lines-", suffix=".tmp", dir=folder)
        with os.fdopen(handle, "wb") as file:
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
        shutil.copymode(path, temporary)
        for wait in (*RETRY_WAITS, None):
            with open(path, "rb") as file:
                if file.read() != note.data:
                    raise Stop(f"{note.path} changed while the script was running")
            try:
                os.replace(temporary, path)
                break
            except PermissionError:
                if wait is None:
                    raise
                time.sleep(wait)
        temporary = None
        sync_folder(folder)
    except OSError as error:
        raise Stop(f"cannot write {note.path}: {error.strerror}") from error
    finally:
        if temporary is not None:
            try:
                os.unlink(temporary)
            except OSError:
                print(f"remove this temporary file: {temporary}", file=sys.stderr)


def count_lines(groups: list[tuple[bytes, ...]]) -> int:
    return sum(len(group) for group in groups)


def run(plan: dict, dry_run: bool) -> None:
    move = Move(plan)
    missing = move.missing_everywhere()
    for index, part in enumerate(plan["moves"]):
        there = part["count"] - count_lines(missing[index])
        print(f"{part['count']} lines to {part['to']} ({there} already there)")
    print(f"{move.stays} lines of the snapshot stay, and {move.added} added since")
    if move.complete:
        print("already complete: nothing to write")
        return
    if dry_run:
        print("dry run: nothing written")
        return
    written: list[str] = []
    try:
        for index, note in enumerate(move.destinations):
            if missing[index]:
                replace_file(note, with_entries(note, missing[index]))
                written.append(note.path)
        move.destinations = [Note(note.path) for note in move.destinations]
        for index, left in enumerate(move.missing_everywhere()):
            if left:
                raise Stop(f"{count_lines(left)} lines did not arrive in {move.destinations[index].path}")
        move.read_source()  # again, because another program may have added a line
        if not move.complete:
            replace_file(move.source, without_lines(move.source, move.target))
    except Stop as stop:
        if written:
            raise Stop(f"{stop}\nalready written: {', '.join(written)}\nnothing was removed from the source") from stop
        raise
    print(f"moved {len(move.target)} lines out of {plan['source']}")


def main(arguments: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("plan", help="the JSON plan")
    parser.add_argument("--dry-run", action="store_true", help="do the checks and write nothing")
    options = parser.parse_args(arguments)
    try:
        run(read_plan(options.plan), options.dry_run)
    except Stop as stop:
        print(f"stopped: {stop}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
