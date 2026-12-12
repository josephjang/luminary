"""Checkpoint-owned web issue reservations; see web-issue.md before use."""

import hashlib
import json
import re
import sys
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit

try:
    import fcntl
except ImportError:
    fcntl = None


class Hold(ValueError):
    """Exclusive ownership has not been established."""


def prepare(request):
    if set(request) != {"runs", "checkpoint", "token", "identities"}:
        raise Hold("invalid reservation request")
    runs = Path(request["runs"])
    checkpoint = Path(request["checkpoint"])
    if not runs.is_absolute() or not checkpoint.is_absolute():
        raise Hold("absolute configured paths required")
    runs, checkpoint = runs.resolve(strict=True), checkpoint.resolve(strict=True)
    if not runs.is_dir() or not checkpoint.is_file() or not checkpoint.is_relative_to(runs):
        raise Hold("checkpoint must exist under the runs root")
    token = request["token"]
    if not isinstance(token, str) or not re.fullmatch(r"[0-9a-f]{32}", token):
        raise Hold("invalid attempt token")
    identities = request["identities"]
    if not isinstance(identities, list) or not identities:
        raise Hold("canonical identity and registered aliases required")
    for identity in identities:
        if not isinstance(identity, str):
            raise Hold("invalid source identity")
        parsed = urlsplit(identity)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc or parsed.username:
            raise Hold("invalid source identity")
    owner = dict(checkpoint=str(checkpoint), token=token,
                 identities=sorted({identity.rstrip("/") for identity in identities}))
    return runs / ".web-issue-reservations", owner


def paths(root, owner):
    return [root / (hashlib.sha256(identity.encode("utf-8")).hexdigest() + ".json")
            for identity in owner["identities"]]


@contextmanager
def changing(root):
    if fcntl is None:
        raise Hold("runtime lacks shared advisory locking")
    root.mkdir(mode=0o700, exist_ok=True)
    # Never unlink this mutex: all sessions must lock the same inode.
    with (root / ".guard").open("a", encoding="utf-8") as guard:
        try:
            fcntl.flock(guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise Hold("reservation update busy or locking unavailable") from exc
        try:
            yield
        finally:
            fcntl.flock(guard, fcntl.LOCK_UN)


def reserve(request):
    root, owner = prepare(request)
    with changing(root):
        targets = paths(root, owner)
        if any(path.exists() or path.is_symlink() for path in targets):
            raise Hold("issue reservation exists; reconcile its checkpoint")
        # A failed or interrupted write deliberately leaves ownership pending.
        for path in targets:
            with path.open("x", encoding="utf-8") as out:
                json.dump(owner, out, ensure_ascii=False, sort_keys=True)
                out.write("\n")


def release(request):
    root, owner = prepare(request)
    with changing(root):
        targets = []
        for path in paths(root, owner):
            if not path.exists() and not path.is_symlink():
                continue  # An interrupted acquisition may have created only some aliases.
            if path.is_symlink() or json.loads(path.read_text(encoding="utf-8")) != owner:
                raise Hold("reservation owner differs; leave ownership pending")
            targets.append(path)
        # Validate every surviving reservation before removing any.
        for path in targets:
            path.unlink()


def main(args):
    if args not in (["reserve"], ["release"]):
        sys.exit("usage: issue_reservation.py reserve|release")
    try:
        request = json.loads(Path("reservation.json").read_text(encoding="utf-8"))
        if not isinstance(request, dict):
            raise Hold("invalid reservation request")
        {"reserve": reserve, "release": release}[args[0]](request)
    except Hold as exc:
        sys.exit("hold: " + str(exc))
    except (OSError, ValueError, TypeError, AttributeError):
        sys.exit("hold: unavailable or uncertain reservation; reconcile checkpoint")
    print("reservation: " + args[0] + " confirmed")


if __name__ == "__main__":
    main(sys.argv[1:])
