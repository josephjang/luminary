#!/usr/bin/env python3
"""Read-only scanner for Luminary learning records (retro skill).

Scans <area>/decisions.md, <area>/feedback/*.md, and <area>/runs/**/*.md
using only the Python 3 standard library, with zero writes to disk.
"""

from __future__ import annotations

import argparse
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from datetime import date, timedelta
from enum import Enum
import hashlib
import json
from pathlib import Path
import re
import sys
from typing import Any, NamedTuple
import unicodedata

# Numbers are bounded by "no further digit", not by \b: a CJK letter is a word character, so \b fails
# before a particle attached to the number.
ISO_DATE_RE = re.compile(r"(?<!\d)(\d{4}-\d{2}-\d{2})(?!\d)")
STRUCTURED_CANDIDATE_RE = re.compile(
    r"^\s*[-*]\s+candidate\s+(principle|mechanism)\s*:\s*(?:\[project\s*:\s*([^\]]+)\]\s*)?(.+?)\s*$",
    re.IGNORECASE,
)
# What follows a decision field label: an optional parenthetical note, then an ASCII or full-width colon.
FIELD_VALUE_RE = re.compile(r"(?:[(（][^)）]*[)）]\s*)?[:：](.*)")
# What may follow an empty marker in an observed field that is still empty: a note after a semicolon, or one in
# parentheses that ends the text.
EMPTY_MARKER_NOTE_RE = re.compile(r"\s*(?:[;；].*|[(（][^()（）]*[)）][\s.,:;]*)")
# A line that starts a new Markdown block: a list item, a heading, a quote or a thematic break.
BLOCK_START_RE = re.compile(r"\s*(?:(?:[-*+]|\d+[.)]|#{1,6})(?:\s|$)|>|([-*_])(?:\s*\1){2,}\s*$)")
# A quote counts only around a whole comma-separated item; any other one, such as an apostrophe, is plain text.
QUOTED_ITEM_RE = re.compile(r"""\s*(['"])(.*?)\1\s*(?:,|\Z)""", re.DOTALL)
RECORD_CHECK_RE = re.compile(r"^\s*(?:-\s+)?Record check\s*:", re.MULTILINE)
RETRO_META_RE = re.compile(r"^\s*(?:-\s+)?retro\s*:\s*(.+)$", re.MULTILINE)
MADE_RE = re.compile(r"(\d{4}-\d{2}-\d{2})\s+(\d{2}:\d{2})")
VIOLATIONS_COUNT_RE = re.compile(r"\bviolations\s*=\s*(\d+)(?!\d)", re.IGNORECASE)
# In a markdown table, \| is a pipe inside a cell and any other pipe ends the cell.
CELL_SEPARATOR_RE = re.compile(r"(?<!\\)\|")
REVISIT_DATE_RE = re.compile(r"\brevisit(?:\s*[:=]\s*|\s+)(\d{4}-\d{2}-\d{2})(?!\d)", re.IGNORECASE)

# A line that opens a fenced code block. After backticks, a further backtick makes it inline code instead.
FENCE_OPEN_RE = re.compile(r"\s*(`{3,}(?=[^`]*$)|~{3,})")
# Written right after a backtick, the comment opener is quoted code, not a comment.
COMMENT_OPEN_RE = re.compile(r"(?<!`)<!--")

DEFAULT_EMPTY_MARKERS = ("(empty)", "-", "none", "pending")
DEFAULT_CANDIDATE_TERMS = ("candidate principle", "candidate mechanism", "candidate")
DEFAULT_NEGATION_TERMS = ("not a candidate", "no candidate")

CLOSED_FEEDBACK_STATUSES = frozenset({"applied", "check", "retired"})
# A ledger outcome that closes a feedback note sets the file status of the same name.
CLOSED_LEDGER_OUTCOMES = CLOSED_FEEDBACK_STATUSES | {"adopted", "rejected", "reversed"}
# An outcome that leaves the item waiting for a later retro.
OPEN_LEDGER_OUTCOMES = frozenset({"defer", "queued-check", "queued-mechanism"})
KNOWN_LEDGER_OUTCOMES = CLOSED_LEDGER_OUTCOMES | OPEN_LEDGER_OUTCOMES | {"extended", "kept", "observed"}

# Open candidates of recent runs in one scan: well above the agenda cap, so that duplicates can still be
# clustered, but few enough for a session to read after a long gap between retros.
RECENT_CANDIDATE_LIMIT = 50

# A run record may arrive after the retro that read its neighbours, from a session that ended after midnight or a
# machine that synced late. Runs of the as-of date and of this many days before it therefore stay open.
LATE_RUN_DAYS = 3


class LedgerState(Enum):
    """What an item's newest ledger row means for this scan."""

    NONE = "none"  # no row, or one that leaves the answer to the item's source (observed, extended, kept)
    CLOSED = "closed"  # settled
    SUPPRESSED = "suppressed"  # deferred or queued, and not due yet
    READY = "ready"  # deferred or queued, and due: listed in continuity_items only


def _normalize_marker(text: str) -> str:
    """Return the form in which an empty marker and the text checked against it are compared."""
    return text.strip().rstrip(".,:;").strip().casefold()


@dataclass
class PolicyConfig:
    entry_heading: str = "### "
    due_label: str = "Observation date:"
    observed_label: str = "Observed:"
    empty_markers: list[str] = field(default_factory=lambda: list(DEFAULT_EMPTY_MARKERS))
    candidate_terms: list[str] = field(default_factory=lambda: list(DEFAULT_CANDIDATE_TERMS))
    negation_terms: list[str] = field(default_factory=lambda: list(DEFAULT_NEGATION_TERMS))
    initial_recent_days: int = 7
    overdue_decisions: int = 5
    older_feedback: int = 5
    older_runs: int = 20
    agenda_soft_cap: int = 10
    queued_revisit_days: int = 14
    project_candidates: str = "separate"
    health_digest: bool = True

    def normalized_empty_markers(self) -> set[str]:
        """Return the markers as _normalize_marker gives them, without those of punctuation only."""
        return {_normalize_marker(marker) for marker in self.empty_markers} - {""}


@dataclass
class RetroHistory:
    """What the earlier retro records say: when the last review was, how far reading got, and the ledger."""

    retro_runs_count: int
    last_retro_as_of: str | None  # None before the first review, as is the run key
    last_retro_run_key: str | None
    cutoff: str
    recent_up_to: str | None  # a run key, or None when no recent run was read
    older_down_to: str | None  # a run key, None when no older run was read, or "exhausted"
    latest_ledger: dict[str, dict[str, Any]]  # the newest row of each item_id


def _line_end(text: str, pos: int) -> int:
    end = text.find("\n", pos)
    return end if end != -1 else len(text)


def _iter_markdown_lines(text: str) -> Iterator[tuple[str, bool]]:
    """Yield each line outside HTML comments, with whether it is in a fenced code block.

    The lines that open and close a block are in it. A comment opener inside a block, or one that is
    never closed, is plain text.
    """
    text = text.replace("\r\n", "\n")
    fence = ""
    pos = 0
    while pos < len(text):
        end = _line_end(text, pos)
        if fence:
            line = text[pos:end]
            yield line, True
            # Only a bare run of the same character, at least as long as the opening one, closes the block.
            run = line.strip()
            if len(run) >= len(fence) and not run.strip(fence[0]):
                fence = ""
        else:
            while not FENCE_OPEN_RE.match(text[pos:end]):
                opener = COMMENT_OPEN_RE.search(text, pos, end)
                close = text.find("-->", opener.end()) if opener else -1
                if close == -1:
                    break
                text = text[: opener.start()] + text[close + len("-->") :]
                end = _line_end(text, pos)
            line = text[pos:end]
            m_open = FENCE_OPEN_RE.match(line)
            fence = m_open.group(1) if m_open else ""
            yield line, bool(fence)
        pos = end + 1


def _strip_comments_and_fences(text: str) -> str:
    return "\n".join(line for line, in_fence in _iter_markdown_lines(text) if not in_fence)


def _strip_quotes(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"', "`"):
        return value[1:-1].strip()
    return value


def _split_csv(value: str) -> list[str]:
    items: list[str] = []
    pos = 0
    while pos < len(value):
        m = QUOTED_ITEM_RE.match(value, pos)
        if m:
            raw = m.group(2)
            pos = m.end()
        else:
            comma = value.find(",", pos)
            end = comma if comma != -1 else len(value)
            raw = value[pos:end]
            pos = end + 1
        token = _strip_quotes(raw)
        if token:
            items.append(token)
    return items


def _dedup_preserve(items: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        low = item.casefold()
        if low and low not in seen:
            seen.add(low)
            result.append(item)
    return result


def _label_setting(raw: str) -> str | None:
    return _strip_quotes(raw) or None


def _heading_setting(raw: str) -> str | None:
    heading = _strip_quotes(raw)
    return heading + " " if heading else None


def _list_setting(defaults: tuple[str, ...]) -> Callable[[str], list[str]]:
    return lambda raw: _dedup_preserve([*defaults, *_split_csv(raw)])


def _count_setting(raw: str) -> int:
    num = int(_strip_quotes(raw))
    if num < 0:
        raise ValueError("negative")
    return num


# The settings that templates/retro-policy.md lists as "name: value", by section and name. The name is also the
# PolicyConfig field. The converter returns None for a blank value that leaves the default.
POLICY_SETTINGS: dict[tuple[str, str], Callable[[str], Any]] = {
    ("decision fields", "entry_heading"): _heading_setting,
    ("decision fields", "due_label"): _label_setting,
    ("decision fields", "observed_label"): _label_setting,
    ("decision fields", "empty_markers"): _list_setting(DEFAULT_EMPTY_MARKERS),
    ("legacy candidate terms", "candidate_terms"): _list_setting(DEFAULT_CANDIDATE_TERMS),
    ("legacy candidate terms", "negation_terms"): _list_setting(DEFAULT_NEGATION_TERMS),
    ("batch limits", "initial_recent_days"): _count_setting,
    ("batch limits", "overdue_decisions"): _count_setting,
    ("batch limits", "older_feedback"): _count_setting,
    ("batch limits", "older_runs"): _count_setting,
    ("batch limits", "agenda_soft_cap"): _count_setting,
    ("batch limits", "queued_revisit_days"): _count_setting,
}
KEYED_POLICY_SECTIONS = frozenset(section for section, _ in POLICY_SETTINGS)


def parse_policy(policy_path: Path | None, warnings: list[str]) -> PolicyConfig:
    cfg = PolicyConfig()
    if policy_path is None:
        return cfg
    if not policy_path.is_file():
        warnings.append(f"Policy file {policy_path} does not exist; the built-in defaults are used.")
        return cfg

    try:
        raw = policy_path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError as exc:
        warnings.append(f"Could not read policy file {policy_path}: {exc}")
        return cfg

    cleaned = _strip_comments_and_fences(raw)
    section = ""
    for line in cleaned.splitlines():
        m_sec = re.match(r"^##\s+(.+?)\s*$", line)
        if m_sec:
            section = m_sec.group(1).strip().casefold()
            continue

        m_bullet = re.match(r"^\s*[-*]\s+(.+?)\s*$", line)
        if not m_bullet or not section:
            continue
        content = m_bullet.group(1).strip()

        if section == "project candidates":
            val = _strip_quotes(content.split(":", 1)[-1]).casefold()
            if val in ("separate", "omit"):
                cfg.project_candidates = val
            continue
        if section == "health digest":
            val = _strip_quotes(content.split(":", 1)[-1]).casefold()
            if val in ("on", "true", "yes"):
                cfg.health_digest = True
            elif val in ("off", "false", "no"):
                cfg.health_digest = False
            continue

        if section not in KEYED_POLICY_SECTIONS:
            continue
        raw_key, _, raw_val = (part.strip() for part in content.partition(":"))
        key = re.sub(r"[\s\-]+", "_", raw_key.casefold())
        convert = POLICY_SETTINGS.get((section, key))
        if convert is None:
            warnings.append(
                f"Unknown setting '{raw_key}' in policy section '{section}'; templates/retro-policy.md lists the names."
            )
            continue
        try:
            value = convert(raw_val)
        except ValueError:
            warnings.append(f"Invalid integer for batch limit '{raw_key}': {raw_val}")
            continue
        if value is not None:
            setattr(cfg, key, value)

    return cfg


def parse_frontmatter(text: str, source_name: str, warnings: list[str]) -> tuple[dict[str, Any], str]:
    normalized = text.replace("\r\n", "\n")
    if not normalized.startswith("---\n") and normalized != "---":
        return {}, normalized

    end_match = re.search(r"\n---[ \t]*(?:\n|$)", normalized[3:])
    if not end_match:
        warnings.append(f"Unterminated frontmatter in {source_name}")
        return {}, normalized

    fm_block = normalized[4 : 3 + end_match.start()]
    body = normalized[3 + end_match.end() :]
    data: dict[str, Any] = {}
    current_list_key: str | None = None

    for raw_line in fm_block.splitlines():
        if not raw_line.strip() or raw_line.lstrip().startswith("#"):
            continue
        m_list_item = re.match(r"^\s*-\s+(.*)$", raw_line)
        if m_list_item and current_list_key is not None:
            item = _strip_quotes(m_list_item.group(1))
            if item:
                data[current_list_key].append(item)
            continue

        current_list_key = None
        m_kv = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$", raw_line)
        if not m_kv:
            warnings.append(f"Unparsed frontmatter line in {source_name}: {raw_line.strip()}")
            continue

        key = m_kv.group(1).strip()
        raw_val = m_kv.group(2).strip()
        if raw_val == "":
            data[key] = []
            current_list_key = key
        elif raw_val.startswith("[") and raw_val.endswith("]"):
            inner = raw_val[1:-1].strip()
            data[key] = _split_csv(inner) if inner else []
        else:
            data[key] = _strip_quotes(raw_val)

    return data, body


def _frontmatter_text(fm: dict[str, Any], key: str, default: str = "") -> str:
    """Return a value as stripped text, or the default when it is missing, blank or a list."""
    # parse_frontmatter stores a blank value as an empty list, since a block list may follow it.
    value = fm.get(key)
    return (value.strip() if isinstance(value, str) else "") or default


def _extract_section(body: str, heading: str) -> str:
    target = heading.strip().casefold()
    in_section = False
    captured: list[str] = []

    for line, in_fence in _iter_markdown_lines(body):
        m_h2 = None if in_fence else re.match(r"^##\s+(.+?)\s*$", line)
        if m_h2:
            if in_section:
                break
            in_section = m_h2.group(1).strip().casefold() == target
        elif in_section:
            # Fenced lines stay: a record may hold its metadata line or its ledger in a code block.
            captured.append(line)

    return "\n".join(captured)


def _parse_iso_date(value: str | None) -> date | None:
    if not value:
        return None
    m = ISO_DATE_RE.search(value)
    if not m:
        return None
    try:
        return date.fromisoformat(m.group(1))
    except ValueError:
        return None


def _parse_retro_meta(result_text: str) -> dict[str, str] | None:
    m = RETRO_META_RE.search(result_text)
    if not m:
        return None
    meta: dict[str, str] = {}
    for part in m.group(1).split("|"):
        token = part.strip()
        if not token:
            continue
        if " " not in token:
            continue
        k, v = token.split(" ", 1)
        meta[k.strip().casefold()] = v.strip()
    if "as-of" not in meta:
        return None
    if _parse_iso_date(meta.get("as-of")) is None:
        return None
    return meta


def _split_table_row(row: str) -> list[str]:
    cells = CELL_SEPARATOR_RE.split(row.strip())
    # The pipes around the row leave an empty piece at each end.
    if not cells[0]:
        cells = cells[1:]
    if cells and not cells[-1]:
        cells = cells[:-1]
    return [cell.strip().replace("\\|", "|") for cell in cells]


def _parse_ledger_rows(result_text: str, run_key: str, warnings: list[str]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    lines = result_text.splitlines()
    in_table = False
    headers: list[str] = []

    for line in lines:
        stripped = line.strip()
        if not stripped.startswith("|"):
            if in_table:
                in_table = False
                headers = []
            continue
        cells = _split_table_row(stripped)
        if not in_table:
            norm_headers = [c.casefold().replace(" ", "_") for c in cells]
            if "item_id" in norm_headers and "outcome" in norm_headers:
                headers = norm_headers
                in_table = True
            continue
        if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
            continue
        if len(cells) < len(headers):
            cells.extend([""] * (len(headers) - len(cells)))
        row = {headers[i]: cells[i] for i in range(len(headers))}
        if not row["item_id"]:
            continue
        if len(cells) > len(headers):
            warnings.append(
                f"Ledger row {row['item_id']} in {run_key} has {len(cells)} cells for {len(headers)} columns; a pipe inside a cell is written \\|."
            )
        if row["outcome"].casefold() not in KNOWN_LEDGER_OUTCOMES:
            warnings.append(f"Ledger row {row['item_id']} in {run_key} has an unknown outcome: '{row['outcome']}'.")
        rows.append(row)
    return rows


def _retro_sort_key(meta: dict[str, str] | None, fm_date: str, run_key: str) -> tuple[str, str, str]:
    made_val = ""
    if meta and meta.get("made"):
        m = MADE_RE.search(meta["made"])
        if m:
            made_val = f"{m.group(1)} {m.group(2)}"
    if not made_val:
        d = _parse_iso_date(meta.get("as-of") if meta else None) or _parse_iso_date(fm_date)
        made_val = f"{d.isoformat() if d else '0000-00-00'} 00:00"
    return (made_val, fm_date or "0000-00-00", run_key)


def _record_date(fm: dict[str, Any], path: Path) -> str:
    """Return the ISO date of a run record or a feedback note: the frontmatter's, else the file name's."""
    d = _parse_iso_date(_frontmatter_text(fm, "date")) or _parse_iso_date(path.stem)
    return d.isoformat() if d else "0000-00-00"


class RunRecord(NamedTuple):
    run_key: str
    path: Path
    frontmatter: dict[str, Any]
    body: str


def _load_runs(runs_dir: Path, warnings: list[str]) -> list[RunRecord]:
    """Read every run record once, in path order; one that cannot be read is left out with a warning."""
    records: list[RunRecord] = []
    if runs_dir.is_dir():
        for path in sorted(runs_dir.rglob("*.md")):
            run_key = path.relative_to(runs_dir).as_posix()
            try:
                text = path.read_text(encoding="utf-8-sig", errors="replace")
            except OSError as exc:
                warnings.append(f"Could not read run record {run_key}: {exc}")
                continue
            records.append(RunRecord(run_key, path, *parse_frontmatter(text, run_key, warnings)))
    return records


def load_retro_history(
    records: list[RunRecord], as_of: date, cfg: PolicyConfig, warnings: list[str]
) -> RetroHistory:
    retro_runs: list[dict[str, Any]] = []
    for run_key, path, fm, body in records:
        if _frontmatter_text(fm, "skill").casefold() != "retro":
            continue
        outcome = _frontmatter_text(fm, "outcome").casefold()
        if outcome in ("blocked", "cancelled"):
            continue
        result_sec = _extract_section(body, "Result")
        meta = _parse_retro_meta(result_sec)
        rows = _parse_ledger_rows(result_sec, run_key, warnings)
        fm_date = _record_date(fm, path)
        retro_runs.append(
            {
                "run_key": run_key,
                "date": fm_date,
                "outcome": outcome,
                "meta": meta,
                "rows": rows,
                "sort_key": _retro_sort_key(meta, fm_date, run_key),
            }
        )

    retro_runs.sort(key=lambda r: r["sort_key"])

    latest_valid_meta_run: dict[str, Any] | None = None
    earliest_valid_meta_run: dict[str, Any] | None = None
    # A carry-forward record only holds later answers: it scanned nothing, so it is not the last review.
    last_scanned_run: dict[str, Any] | None = None
    latest_ledger: dict[str, dict[str, Any]] = {}

    for r in retro_runs:
        if r["meta"] is not None:
            if earliest_valid_meta_run is None:
                earliest_valid_meta_run = r
            latest_valid_meta_run = r
            if r["meta"].get("scanner", "").casefold() != "carry-forward":
                last_scanned_run = r

        row_as_of = (
            r["meta"]["as-of"]
            if r["meta"] is not None
            else r["date"]
        )
        for row in r["rows"]:
            item_id = row["item_id"].strip()
            note = row.get("note", "").strip()
            revisit_m = REVISIT_DATE_RE.search(note)
            viol_m = VIOLATIONS_COUNT_RE.search(note)
            recorded_violations = int(viol_m.group(1)) if viol_m else None
            outcome = row.get("outcome", "").strip().casefold()
            if outcome == "applied":
                applied_violations = recorded_violations
            elif outcome in OPEN_LEDGER_OUTCOMES and item_id in latest_ledger:
                applied_violations = latest_ledger[item_id]["applied_violations"]
            else:
                applied_violations = None
            latest_ledger[item_id] = {
                "item_id": item_id,
                "kind": row.get("kind", "").strip().casefold(),
                "title": row.get("title", "").strip(),
                "outcome": outcome,
                "note": note,
                "run_key": r["run_key"],
                "as_of": row_as_of,
                "revisit_date": revisit_m.group(1) if revisit_m else None,
                "recorded_violations": recorded_violations,
                # The count when the rule was absorbed; a deferral or a queued check after that keeps it.
                "applied_violations": applied_violations,
            }

    if last_scanned_run is not None:
        last_retro_as_of = last_scanned_run["meta"]["as-of"]
        last_retro_run_key = last_scanned_run["run_key"]
    else:
        last_retro_as_of = None
        last_retro_run_key = None

    if latest_valid_meta_run is not None:
        meta = latest_valid_meta_run["meta"]
        cutoff_val = meta.get("cutoff")
        if _parse_iso_date(cutoff_val) is None:
            earliest_as_of = _parse_iso_date(earliest_valid_meta_run["meta"]["as-of"])
            assert earliest_as_of is not None
            cutoff_val = (earliest_as_of - timedelta(days=cfg.initial_recent_days)).isoformat()

        raw_recent = meta.get("recent_up_to", "none")
        recent_up_to = None if raw_recent.casefold() in ("none", "-", "") else raw_recent

        raw_older = meta.get("older_down_to", "none")
        if raw_older.casefold() == "exhausted":
            older_down_to = "exhausted"
        elif raw_older.casefold() in ("none", "-", ""):
            older_down_to = None
        else:
            older_down_to = raw_older
    else:
        cutoff_val = (as_of - timedelta(days=cfg.initial_recent_days)).isoformat()
        recent_up_to = None
        older_down_to = None

    return RetroHistory(
        retro_runs_count=len(retro_runs),
        last_retro_as_of=last_retro_as_of,
        last_retro_run_key=last_retro_run_key,
        cutoff=cutoff_val,
        recent_up_to=recent_up_to,
        older_down_to=older_down_to,
        latest_ledger=latest_ledger,
    )


def _ledger_row_age_days(row: dict[str, Any], as_of: date) -> int | None:
    row_date = _parse_iso_date(row["as_of"])
    return (as_of - row_date).days if row_date is not None else None


def _resolve_ledger_state(
    row: dict[str, Any] | None, as_of: date, cfg: PolicyConfig, include_deferred: bool
) -> LedgerState:
    if row is None:
        return LedgerState.NONE
    outcome = row["outcome"]
    if outcome in CLOSED_LEDGER_OUTCOMES:
        return LedgerState.CLOSED
    if outcome not in OPEN_LEDGER_OUTCOMES:
        return LedgerState.NONE

    revisit = _parse_iso_date(row["revisit_date"])
    if include_deferred:
        ready = True
    elif revisit is not None:
        ready = revisit <= as_of
    elif outcome == "defer":
        ready = True
    else:
        age_days = _ledger_row_age_days(row, as_of)
        ready = age_days is None or age_days >= cfg.queued_revisit_days
    return LedgerState.READY if ready else LedgerState.SUPPRESSED


def _unicode_slug(text: str) -> str:
    norm = unicodedata.normalize("NFKC", text).casefold()
    chars: list[str] = []
    prev_dash = False
    for ch in norm:
        if ch.isalnum():
            chars.append(ch)
            prev_dash = False
        elif not prev_dash:
            chars.append("-")
            prev_dash = True
    slug = "".join(chars).strip("-")
    if len(slug) > 64:
        slug = slug[:64].rstrip("-")
    if not slug:
        slug = hashlib.sha256(norm.encode("utf-8")).hexdigest()[:8]
    return slug


def _is_empty_marker(value: str, empty_markers_cf: set[str]) -> bool:
    marker = _normalize_marker(value)
    return not marker or marker in empty_markers_cf


def _is_empty_observation(observed: str, empty_markers_cf: set[str]) -> bool:
    if _is_empty_marker(observed, empty_markers_cf):
        return True
    if "\n" in observed:
        return False
    folded = observed.casefold()
    for marker in empty_markers_cf:
        if not folded.startswith(marker):
            continue
        # No observation starts with a marker in parentheses, such as "(empty)", so any note may follow it.
        if marker[0] in "(（" and marker[-1] in ")）":
            return True
        if EMPTY_MARKER_NOTE_RE.fullmatch(folded, len(marker)):
            return True
    return False


def _starts_with_empty_marker(text: str, empty_markers_cf: set[str]) -> bool:
    folded = text.casefold()
    return any(re.match(re.escape(marker) + r"(?![\w-])", folded) for marker in empty_markers_cf)


def _casefold_prefix_end(text: str, folded_prefix: str) -> int | None:
    """Return the length of the shortest prefix of text that casefolds to folded_prefix, or None."""
    # Casefolding can lengthen text (sharp s becomes "ss") but never shortens it.
    for end in range(min(len(text), len(folded_prefix)) + 1):
        if text[:end].casefold() == folded_prefix:
            return end
    return None


def _match_field_line(line: str, label: str) -> str | None:
    stripped = re.sub(r"^\s*[-*]\s+", "", line).strip()
    stripped = stripped.replace("**", "")
    end = _casefold_prefix_end(stripped, label.strip().rstrip(":：").casefold())
    if end is None:
        return None
    rest = stripped[end:].lstrip()
    m = FIELD_VALUE_RE.match(rest)
    return m.group(1).strip() if m else None


def _continues_list_item(line: str, cfg: PolicyConfig) -> bool:
    """Tell whether an unindented line right below the text of a list item still belongs to it, as in Markdown."""
    labels = (cfg.due_label, cfg.observed_label)
    return not BLOCK_START_RE.match(line) and all(_match_field_line(line, label) is None for label in labels)


def _due_date_texts(due_text: str) -> list[str]:
    """Return the date-shaped texts of the primary due clause, or of the whole text when that clause is blank."""
    primary = re.split(r"[;；(（]", due_text, maxsplit=1)[0]
    return ISO_DATE_RE.findall(primary if primary.strip() else due_text)


def _classify_due_text(
    due_text: str, as_of: date, empty_markers_cf: set[str]
) -> tuple[str, str | None]:
    if _is_empty_marker(due_text, empty_markers_cf):
        return ("no_due", None)

    eff_date_str = next(iter(_due_date_texts(due_text)), None)
    if eff_date_str is None:
        lead_clause = re.split(r"[.;；(（]", due_text, maxsplit=1)[0]
        if _is_empty_marker(lead_clause, empty_markers_cf):
            return ("no_due", None)

    eff_date = _parse_iso_date(eff_date_str)
    if eff_date is not None:
        if eff_date <= as_of:
            return ("overdue_date", eff_date.isoformat())
        # Check whether removing the effective date + trailing parentheticals/punctuation leaves any event text
        without_parens = re.sub(r"[(（][^)）]*[)）]", "", due_text)
        without_date = without_parens.replace(eff_date.isoformat(), "", 1)
        remainder = re.sub(r"[\s.,:;/-]+", "", without_date)
        if not remainder:
            return ("upcoming", eff_date.isoformat())
        return ("event_due", eff_date.isoformat())

    return ("event_due", None)


def _split_entries(text: str, prefix: str) -> list[tuple[str, list[str]]]:
    """Split the text into entries: each heading without its prefix, and the lines below it."""
    entries: list[tuple[str, list[str]]] = []
    for line, in_fence in _iter_markdown_lines(text):
        if in_fence:
            line = ""  # not the entry's own text, but it still separates the lines around it
        if line.startswith(prefix) and not line.startswith(prefix.rstrip() + "#"):
            entries.append((line[len(prefix) :].strip(), []))
        elif entries:
            entries[-1][1].append(line)
    return entries


def _read_entry_fields(lines: list[str], cfg: PolicyConfig) -> tuple[str, str]:
    """Return the due text and the observed text of an entry, each empty when its field is missing."""
    due_text = ""
    observed_parts: list[str] = []
    in_obs_block = False
    after_blank = False

    for line in lines:
        if in_obs_block:
            if not line.strip():
                after_blank = True
                continue
            indented = re.match(r"\s{2}|\t", line) is not None
            if indented or (not after_blank and _continues_list_item(line, cfg)):
                observed_parts.append(re.sub(r"^[-*]\s+", "", line.strip()))
                after_blank = False
                continue
            in_obs_block = False

        due_val = _match_field_line(line, cfg.due_label)
        if due_val is not None:
            due_text = due_val
            continue

        obs_val = _match_field_line(line, cfg.observed_label)
        if obs_val is not None:
            if obs_val:
                observed_parts.append(obs_val)
            in_obs_block = True
            after_blank = False

    return due_text, "\n".join(observed_parts).strip()


def scan_decisions(
    decisions_path: Path,
    as_of: date,
    cfg: PolicyConfig,
    latest_ledger: dict[str, dict[str, Any]],
    include_deferred: bool,
    warnings: list[str],
) -> dict[str, Any]:
    empty_markers_cf = cfg.normalized_empty_markers()
    closed_ids: set[str] = set()
    dues: dict[str, dict[str, Any]] = {}
    raw = ""
    readable = True
    if decisions_path.is_file():
        try:
            raw = decisions_path.read_text(encoding="utf-8-sig", errors="replace")
        except OSError as exc:
            warnings.append(f"Could not read decisions file {decisions_path}: {exc}")
            readable = False

    entries = _split_entries(raw, cfg.entry_heading)
    seen_base_ids: dict[str, int] = {}
    overdue_all: list[dict[str, Any]] = []
    event_due_all: list[dict[str, Any]] = []
    upcoming_count = 0
    no_due_count = 0
    deferred_overdue_count = 0

    for heading, lines in entries:
        m_date = re.match(r"^(\d{4}-\d{2}-\d{2})\s+(.*)$", heading)
        if m_date:
            entry_date = m_date.group(1)
            title_part = m_date.group(2).strip()
        else:
            entry_date = "undated"
            title_part = heading
        base_id = f"dec:{entry_date}-{_unicode_slug(title_part)}"
        count = seen_base_ids.get(base_id, 0) + 1
        seen_base_ids[base_id] = count
        item_id = base_id if count == 1 else f"{base_id}#{count}"

        due_text, observed = _read_entry_fields(lines, cfg)
        state = _resolve_ledger_state(latest_ledger.get(item_id), as_of, cfg, include_deferred)
        if state is LedgerState.CLOSED:
            closed_ids.add(item_id)
            continue

        bucket, eff_date = _classify_due_text(due_text, as_of, empty_markers_cf)
        dues[item_id] = {"due_text": due_text, "effective_due_date": eff_date}
        if not _is_empty_observation(observed, empty_markers_cf):
            closed_ids.add(item_id)
            if bucket == "overdue_date" and _starts_with_empty_marker(observed, empty_markers_cf):
                shown = observed.replace("\n", " ")
                warnings.append(
                    f"Decision {item_id} counts as observed, but its observed text starts with an empty marker: '{shown}'."
                )
            continue

        for date_text in _due_date_texts(due_text):
            if _parse_iso_date(date_text) is None:
                warnings.append(f"Decision {item_id} has an invalid due date '{date_text}' in: '{due_text}'.")

        if bucket == "no_due":
            no_due_count += 1
            continue
        if bucket == "upcoming":
            upcoming_count += 1
            continue

        if state in (LedgerState.SUPPRESSED, LedgerState.READY):
            # Surfaced via continuity_items when ready; do not duplicate in normal buckets
            if state is LedgerState.SUPPRESSED and bucket == "overdue_date":
                deferred_overdue_count += 1
            continue

        item = {
            "item_id": item_id,
            "kind": "decision",
            "date": entry_date,
            "title": heading,
            **dues[item_id],
            "classification": bucket,
        }
        if bucket == "overdue_date":
            overdue_all.append(item)
        else:
            event_due_all.append(item)

    overdue_all.sort(key=lambda x: (x["effective_due_date"] or "9999-99-99", x["date"], x["item_id"]))
    batch = overdue_all[: cfg.overdue_decisions]
    remaining_overdue = max(0, len(overdue_all) - len(batch))

    return {
        "total_entries": len(entries),
        "existing_ids": closed_ids | dues.keys() if readable else None,
        "closed_ids": closed_ids,
        "dues": dues,
        "overdue_date": batch,
        "remaining_overdue": remaining_overdue,
        "deferred_overdue_count": deferred_overdue_count,
        "event_due": event_due_all,
        "upcoming_count": upcoming_count,
        "no_due_count": no_due_count,
    }


def scan_feedback(
    feedback_dir: Path,
    as_of: date,
    cfg: PolicyConfig,
    history: RetroHistory,
    include_deferred: bool,
    warnings: list[str],
) -> dict[str, Any]:
    existing_ids: set[str] = set()
    closed_ids: set[str] = set()
    repeated_prose: list[dict[str, Any]] = []
    recent_prose: list[dict[str, Any]] = []
    older_prose_candidates: list[dict[str, Any]] = []

    latest_ledger = history.latest_ledger
    recent_since = history.last_retro_as_of or history.cutoff

    files: list[Path] = []
    readable = True
    if feedback_dir.is_dir():
        try:
            # Unlike glob, iterdir reports a folder that cannot be read.
            files = sorted(path for path in feedback_dir.iterdir() if path.match("*.md"))
        except OSError as exc:
            warnings.append(f"Could not read feedback folder {feedback_dir}: {exc}")
            readable = False

    for path in files:
        rel_name = path.name
        try:
            text = path.read_text(encoding="utf-8-sig", errors="replace")
        except OSError as exc:
            warnings.append(f"Could not read feedback file {rel_name}: {exc}")
            readable = False
            continue
        fm, _body = parse_frontmatter(text, rel_name, warnings)
        fb_id = _frontmatter_text(fm, "id", path.stem)
        item_id = f"fb:{fb_id}"
        existing_ids.add(item_id)
        status = _frontmatter_text(fm, "status", "prose").casefold()
        check_val = _frontmatter_text(fm, "check", "none")
        violations_raw = fm.get("violations", [])
        if isinstance(violations_raw, list):
            violations = [str(v).strip() for v in violations_raw if str(v).strip()]
        elif isinstance(violations_raw, str) and violations_raw.strip():
            violations = [violations_raw.strip()]
        else:
            violations = []

        ledger_row = latest_ledger.get(item_id)
        if status in CLOSED_FEEDBACK_STATUSES:
            # Nothing enforces an absorbed rule, so one that was broken again since then is open.
            absorbed_at = ledger_row["applied_violations"] if ledger_row and status == "applied" else None
            if absorbed_at is None or len(violations) <= absorbed_at:
                closed_ids.add(item_id)
                continue

        if check_val.casefold() not in ("none", "-"):
            closed_ids.add(item_id)
            warnings.append(
                f"Feedback {item_id} has check='{check_val}' while status is '{status}'; treating as closed."
            )
            continue

        fb_date_str = _record_date(fm, path)
        item: dict[str, Any] = {
            "item_id": item_id,
            "kind": "feedback",
            "id": fb_id,
            "file": rel_name,
            "date": fb_date_str,
            "domains": fm.get("domains", []) if isinstance(fm.get("domains"), list) else [],
            "target": _frontmatter_text(fm, "target"),
            "rule": _frontmatter_text(fm, "rule"),
            "status": status,
            "check": check_val,
            "violations": violations,
            "violations_count": len(violations),
        }

        if ledger_row is not None:
            out = ledger_row["outcome"]
            state = _resolve_ledger_state(ledger_row, as_of, cfg, include_deferred)
            rec_v = ledger_row["recorded_violations"]
            kept_and_broken = out == "kept" and len(violations) >= (2 if rec_v is None else rec_v + 1)
            if kept_and_broken or status == out == "applied":
                item["resurfaced_reason"] = "new_violations"
                item["previous_violations_count"] = rec_v
                recent_prose.append(item)
                continue
            if out == "kept":
                continue
            if state is LedgerState.CLOSED:
                warnings.append(
                    f"Reconciliation mismatch: {item_id} is status '{status}' on disk but latest retro ledger outcome is '{out}' ({ledger_row['run_key']})."
                )
                item["reconciliation_mismatch"] = out
                recent_prose.append(item)
                continue
            if state in (LedgerState.SUPPRESSED, LedgerState.READY):
                # Surfaced via continuity_items when ready; do not duplicate in normal buckets
                continue

        if len(violations) >= 2:
            repeated_prose.append(item)
        elif ledger_row is None and fb_date_str >= recent_since:
            recent_prose.append(item)
        else:
            older_prose_candidates.append(item)

    older_prose_candidates.sort(
        key=lambda x: (0 if x["violations_count"] == 1 else 1, x["date"], x["item_id"])
    )
    older_batch = older_prose_candidates[: cfg.older_feedback]
    remaining_older = max(0, len(older_prose_candidates) - len(older_batch))

    return {
        "total_files": len(files),
        "existing_ids": existing_ids if readable else None,
        "closed_ids": closed_ids,
        "repeated_prose": repeated_prose,
        "recent_prose": recent_prose,
        "older_prose_batch": older_batch,
        "remaining_older_feedback": remaining_older,
    }


def _extract_candidates_from_learned(
    learned_text: str, run_stem: str, cfg: PolicyConfig
) -> list[dict[str, Any]]:
    cand_terms = [t.casefold() for t in cfg.candidate_terms if t.strip()]
    neg_terms = [t.casefold() for t in cfg.negation_terms if t.strip()]
    empty_markers_cf = cfg.normalized_empty_markers()
    result: list[dict[str, Any]] = []
    # The number in an item_id is the bullet's position among all bullets of the section, so a change
    # of the policy's terms never moves a ledger row to another candidate.
    position = 0

    for line in _strip_comments_and_fences(learned_text).splitlines():
        m_bullet = re.match(r"^\s*[-*]\s+(.+?)\s*$", line)
        if not m_bullet:
            continue
        position += 1
        m_structured = STRUCTURED_CANDIDATE_RE.match(line)
        if m_structured:
            kind = f"candidate-{m_structured.group(1).casefold()}"
            project = m_structured.group(2).strip() if m_structured.group(2) else None
            text = m_structured.group(3).strip()
            if _is_empty_marker(text, empty_markers_cf):  # such as "candidate principle: none"
                continue
        else:
            text = m_bullet.group(1).strip()
            low = text.casefold()
            if any(term in low for term in neg_terms) or not any(term in low for term in cand_terms):
                continue
            # Heuristic guess for unstructured prose; Stage 2 sets the final kind from the text.
            kind = "candidate-principle" if "principle" in low else "candidate-mechanism"
            project = None
        result.append(
            {
                "item_id": f"cand:{run_stem}#{position}",
                "kind": kind,
                "project": project,
                "text": text,
                "structured": m_structured is not None,
            }
        )
    return result


def _has_positive_recall_miss(corrections_text: str, empty_markers_cf: set[str]) -> bool:
    if not corrections_text:
        return False
    for line in corrections_text.splitlines():
        low = line.casefold()
        if "recall miss" not in low:
            continue
        if re.search(r"(?:no|not|not a) recall miss", low):
            continue
        m_after = re.search(
            r"recall miss(?:es)?\s*(?:[:：]|\b(?:is|are)\b)?\s*(\([^)\n]+\)|[^\n.,;()]+)",
            low,
        )
        if m_after:
            token = m_after.group(1).strip().strip("`\"'")
            first_word = token.split()[0] if token else ""
            if token in empty_markers_cf or first_word in empty_markers_cf:
                continue
        return True
    return False


def _health_digest(recent_records: list[dict[str, Any]], cfg: PolicyConfig) -> dict[str, Any]:
    """Count the runs without a record check line and the runs whose corrections name a recall miss."""
    empty_markers_cf = cfg.normalized_empty_markers() | {"none", "no", "false"}
    missing_record_check = 0
    recall_miss_runs = 0
    for rec in recent_records:
        res_sec = _extract_section(rec["body"], "Result")
        if not RECORD_CHECK_RE.search(res_sec):
            missing_record_check += 1
        corr_sec = _extract_section(rec["body"], "Corrections")
        if _has_positive_recall_miss(corr_sec, empty_markers_cf):
            recall_miss_runs += 1

    return {
        "enabled": cfg.health_digest,
        "recent_runs": len(recent_records),
        "missing_record_check": missing_record_check,
        "recall_miss_runs": recall_miss_runs,
    }


def _recent_watermarks(runs: list[tuple[str, str]], previous: str | None, as_of: date) -> list[str]:
    """Return, for each (run key, date) in key order, recent_up_to when that run is the last one inspected.

    The watermark hides every smaller run key, so a run may move it only when its key, not just its date, is
    before the days that stay open.
    """
    open_since = as_of - timedelta(days=LATE_RUN_DAYS)
    open_since_key = f"{open_since:%Y}/{open_since.isoformat()}"
    watermark = previous or "none"
    result: list[str] = []
    for run_key, run_date in runs:
        if run_date < open_since.isoformat() and run_key < open_since_key:
            watermark = run_key
        result.append(watermark)
    return result


def _older_watermarks(run_keys: list[str], remaining: int) -> list[str]:
    """Return, for each run key, newest first, older_down_to when that run is the last one inspected."""
    if run_keys and remaining == 0:
        return [*run_keys[:-1], "exhausted"]
    return list(run_keys)


def scan_runs(
    records: list[RunRecord],
    as_of: date,
    cfg: PolicyConfig,
    history: RetroHistory,
    include_deferred: bool,
) -> dict[str, Any]:
    cutoff = history.cutoff
    recent_up_to = history.recent_up_to
    older_down_to = history.older_down_to
    latest_ledger = history.latest_ledger

    recent_records: list[dict[str, Any]] = []
    older_records: list[dict[str, Any]] = []

    for run_key, path, fm, body in records:
        if _frontmatter_text(fm, "skill").casefold() == "retro":
            continue
        run_date = _record_date(fm, path)
        rec = {
            "run_key": run_key,
            "run_stem": path.stem,
            "date": run_date,
            "body": body,
        }
        if run_date >= cutoff:
            if recent_up_to is None or run_key > recent_up_to:
                recent_records.append(rec)
        else:
            if older_down_to != "exhausted" and (older_down_to is None or run_key < older_down_to):
                older_records.append(rec)

    # Recent runs oldest first, older runs newest first. Both follow the run key, which the watermarks
    # compare, so a run left out of a batch is never behind the watermark of that batch.
    recent_records.sort(key=lambda r: r["run_key"])
    older_records.sort(key=lambda r: r["run_key"], reverse=True)

    def _open_candidates(rec: dict[str, Any]) -> list[dict[str, Any]]:
        learned_sec = _extract_section(rec["body"], "Learned")
        found: list[dict[str, Any]] = []
        for cand in _extract_candidates_from_learned(learned_sec, rec["run_stem"], cfg):
            row = latest_ledger.get(cand["item_id"])
            if _resolve_ledger_state(row, as_of, cfg, include_deferred) is not LedgerState.NONE:
                continue
            if cand["project"] and cfg.project_candidates != "separate":
                continue
            found.append({**cand, "run_key": rec["run_key"], "date": rec["date"]})
        return found

    # Whole runs until the limit; the first run with candidates is always taken, so each scan makes progress.
    recent_batch: list[tuple[dict[str, Any], list[dict[str, Any]]]] = []
    recent_open = 0
    for rec in recent_records:
        candidates = _open_candidates(rec)
        if recent_open and recent_open + len(candidates) > RECENT_CANDIDATE_LIMIT:
            break
        recent_batch.append((rec, candidates))
        recent_open += len(candidates)
    remaining_recent_runs = len(recent_records) - len(recent_batch)

    older_batch = [(rec, _open_candidates(rec)) for rec in older_records[: cfg.older_runs]]
    remaining_older_runs = len(older_records) - len(older_batch)

    recent_watermarks = _recent_watermarks(
        [(rec["run_key"], rec["date"]) for rec, _ in recent_batch], recent_up_to, as_of
    )
    older_watermarks = _older_watermarks([rec["run_key"] for rec, _ in older_batch], remaining_older_runs)

    def _luminary_runs(
        batch: list[tuple[dict[str, Any], list[dict[str, Any]]]], watermarks: list[str]
    ) -> list[dict[str, Any]]:
        runs: list[dict[str, Any]] = []
        for (rec, candidates), watermark in zip(batch, watermarks):
            own = [c for c in candidates if not c["project"]]
            if own:
                runs.append(
                    {
                        "run_key": rec["run_key"],
                        "date": rec["date"],
                        "candidates": own,
                        # To record when this run is the last one inspected; runs without candidates count as inspected.
                        "watermark_if_last": watermark,
                    }
                )
        return runs

    # Suggested watermarks when all returned runs in this scan are inspected
    suggested_recent_up_to = recent_watermarks[-1] if recent_watermarks else (recent_up_to or "none")
    if older_watermarks:
        suggested_older_down_to = older_watermarks[-1]
    elif older_down_to is None and remaining_older_runs == 0:
        suggested_older_down_to = "exhausted"
    else:
        suggested_older_down_to = older_down_to or "none"

    return {
        "recent_runs_scanned": len(recent_batch),
        "recent_runs_with_candidates": _luminary_runs(recent_batch, recent_watermarks),
        "remaining_recent_runs": remaining_recent_runs,
        "older_runs_scanned": len(older_batch),
        "older_runs_with_candidates": _luminary_runs(older_batch, older_watermarks),
        "remaining_older_runs": remaining_older_runs,
        "project_candidates": [c for _, candidates in recent_batch + older_batch for c in candidates if c["project"]],
        "suggested_recent_up_to": suggested_recent_up_to,
        "suggested_older_down_to": suggested_older_down_to,
        # Over all recent runs, those left for a later scan included
        "health_digest": _health_digest(recent_records, cfg),
    }


def build_continuity_items(
    as_of: date,
    cfg: PolicyConfig,
    latest_ledger: dict[str, dict[str, Any]],
    decisions: dict[str, Any],
    feedback: dict[str, Any],
    include_deferred: bool,
    warnings: list[str],
) -> list[dict[str, Any]]:
    # A candidate has no source here: its run may lie behind the watermarks.
    sources = {"dec": decisions, "fb": feedback}
    items: list[dict[str, Any]] = []
    for item_id, row in latest_ledger.items():
        source = sources.get(item_id.partition(":")[0])
        if source is not None and item_id in source["closed_ids"]:
            continue
        if _resolve_ledger_state(row, as_of, cfg, include_deferred) is not LedgerState.READY:
            continue
        # existing_ids is None when the source could not be read in full, so nothing is known to be missing.
        if source is not None and source["existing_ids"] is not None and item_id not in source["existing_ids"]:
            warnings.append(
                f"Item {item_id} has outcome '{row['outcome']}' in {row['run_key']}, but its entry was deleted or renamed; it is left out."
            )
            continue
        # The deadline may have moved since the deferral.
        item = {**row, **decisions["dues"].get(item_id, {})}
        if row["outcome"] == "defer":
            item["continuity_reason"] = "defer_ready"
        else:
            item["age_days"] = _ledger_row_age_days(row, as_of)
            item["continuity_reason"] = "queued_revisit"
        items.append(item)

    items.sort(key=lambda x: (x["as_of"], x["item_id"]))
    return items


def scan_area(
    area_path: Path,
    as_of: date,
    policy_path: Path | None = None,
    include_deferred: bool = False,
) -> dict[str, Any]:
    warnings: list[str] = []
    resolved_policy = policy_path
    if resolved_policy is None:
        default_policy = area_path / "policies" / "retro.md"
        if default_policy.is_file():
            resolved_policy = default_policy

    cfg = parse_policy(resolved_policy, warnings)
    decisions_path = area_path / "decisions.md"
    feedback_dir = area_path / "feedback"

    records = _load_runs(area_path / "runs", warnings)
    history = load_retro_history(records, as_of, cfg, warnings)
    decisions = scan_decisions(
        decisions_path, as_of, cfg, history.latest_ledger, include_deferred, warnings
    )
    feedback = scan_feedback(feedback_dir, as_of, cfg, history, include_deferred, warnings)
    runs = scan_runs(records, as_of, cfg, history, include_deferred)
    continuity = build_continuity_items(
        as_of,
        cfg,
        history.latest_ledger,
        decisions,
        feedback,
        include_deferred,
        warnings,
    )

    return {
        "as_of": as_of.isoformat(),
        "policy_used": resolved_policy.as_posix() if resolved_policy and resolved_policy.is_file() else None,
        "limits": {
            "initial_recent_days": cfg.initial_recent_days,
            "overdue_decisions": cfg.overdue_decisions,
            "older_feedback": cfg.older_feedback,
            "older_runs": cfg.older_runs,
            "agenda_soft_cap": cfg.agenda_soft_cap,
            "queued_revisit_days": cfg.queued_revisit_days,
            "project_candidates": cfg.project_candidates,
            "health_digest": cfg.health_digest,
        },
        "watermarks": {
            "retro_runs_count": history.retro_runs_count,
            "last_retro_as_of": history.last_retro_as_of,
            "last_retro_run_key": history.last_retro_run_key,
            "cutoff": history.cutoff,
            "previous_recent_up_to": history.recent_up_to or "none",
            "previous_older_down_to": history.older_down_to or "none",
            "suggested_recent_up_to": runs["suggested_recent_up_to"],
            "suggested_older_down_to": runs["suggested_older_down_to"],
        },
        "continuity_items": continuity,
        "decisions": {
            "total_entries": decisions["total_entries"],
            "overdue_date": decisions["overdue_date"],
            "remaining_overdue": decisions["remaining_overdue"],
            "deferred_overdue_count": decisions["deferred_overdue_count"],
            "event_due": decisions["event_due"],
            "upcoming_count": decisions["upcoming_count"],
            "no_due_count": decisions["no_due_count"],
        },
        "feedback": {
            "total_files": feedback["total_files"],
            "repeated_prose": feedback["repeated_prose"],
            "recent_prose": feedback["recent_prose"],
            "older_prose_batch": feedback["older_prose_batch"],
            "remaining_older_feedback": feedback["remaining_older_feedback"],
        },
        "runs": {
            "recent_runs_scanned": runs["recent_runs_scanned"],
            "recent_runs_with_candidates": runs["recent_runs_with_candidates"],
            "remaining_recent_runs": runs["remaining_recent_runs"],
            "older_runs_scanned": runs["older_runs_scanned"],
            "older_runs_with_candidates": runs["older_runs_with_candidates"],
            "remaining_older_runs": runs["remaining_older_runs"],
            "project_candidates": runs["project_candidates"],
        },
        "health_digest": runs["health_digest"],
        "warnings": warnings,
    }


def _format_text(data: dict[str, Any]) -> str:
    w = data["watermarks"]
    d = data["decisions"]
    f = data["feedback"]
    r = data["runs"]
    h = data["health_digest"]
    lines = [
        f"retro scan as-of {data['as_of']} (cutoff {w['cutoff']}, prior retros {w['retro_runs_count']})",
        f"watermarks: recent_up_to {w['previous_recent_up_to']} -> {w['suggested_recent_up_to']} | older_down_to {w['previous_older_down_to']} -> {w['suggested_older_down_to']}",
        f"continuity ready: {len(data['continuity_items'])}",
        f"decisions: overdue batch {len(d['overdue_date'])} (remaining {d['remaining_overdue']}), event_due {len(d['event_due'])}, upcoming {d['upcoming_count']}, no_due {d['no_due_count']}",
        f"feedback: repeated {len(f['repeated_prose'])}, recent {len(f['recent_prose'])}, older batch {len(f['older_prose_batch'])} (remaining {f['remaining_older_feedback']})",
        f"runs: recent scanned {r['recent_runs_scanned']} ({len(r['recent_runs_with_candidates'])} with candidates, remaining {r['remaining_recent_runs']}), older scanned {r['older_runs_scanned']} ({len(r['older_runs_with_candidates'])} with candidates, remaining {r['remaining_older_runs']}), project notes {len(r['project_candidates'])}",
    ]
    if h["enabled"]:
        lines.append(
            f"health (recent {h['recent_runs']} runs): missing Record check {h['missing_record_check']}, recall miss {h['recall_miss_runs']}"
        )
    if data["warnings"]:
        lines.append(f"warnings: {len(data['warnings'])}")
    return "\n".join(lines)


def utf8_output() -> None:
    # Piped output on Windows takes the legacy code page, which may not hold the user's notes, so all output is UTF-8.
    # A new encoding alone would also make stderr strict, and a message could then end in a traceback.
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors=stream.errors)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Read-only scanner for Luminary learning records (retro skill)."
    )
    parser.add_argument("--area", required=True, help="Path to the configured Luminary area folder.")
    parser.add_argument("--as-of", required=True, help="As-of ISO date (YYYY-MM-DD).")
    parser.add_argument("--policy", default=None, help="Optional path to <area>/policies/retro.md.")
    parser.add_argument(
        "--include-deferred",
        action="store_true",
        help="Include deferred and queued items whose revisit date has not yet arrived.",
    )
    parser.add_argument("--json", action="store_true", help="Emit structured JSON output.")
    args = parser.parse_args(argv)

    area_path = Path(args.area)
    if not area_path.is_dir():
        print(f"error: area directory does not exist: {area_path}", file=sys.stderr)
        return 2

    try:
        as_of = date.fromisoformat(args.as_of)
    except ValueError:
        print(f"error: --as-of must be an ISO date (YYYY-MM-DD): {args.as_of}", file=sys.stderr)
        return 2

    policy_path = Path(args.policy) if args.policy else None
    result = scan_area(area_path, as_of, policy_path, include_deferred=args.include_deferred)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(_format_text(result))
    return 0


if __name__ == "__main__":
    utf8_output()
    raise SystemExit(main())
