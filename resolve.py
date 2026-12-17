"""Append-only preference log. Python 3.10+. No network.

A temporary override expires back to the permanent preference.
A clear stays cleared when an older backup is merged in.
A preference for one context does not apply in another.
"""


def _label(value):
    return isinstance(value, str) and bool(value.strip()) and value.isprintable()


def check(revisions):
    if not isinstance(revisions, list):
        raise ValueError("expected a list of revisions")
    seen = set()
    for index, rev in enumerate(revisions):
        if not isinstance(rev, dict):
            raise ValueError(f"revision {index} is not an object")
        for key in ("id", "key", "context"):
            if not _label(rev.get(key)):
                raise ValueError(f"revision {index} has invalid {key}")
        if rev["id"] in seen:
            raise ValueError("duplicate revision id")
        seen.add(rev["id"])
        start, expiry, value = rev.get("start"), rev.get("expiry"), rev.get("value", "")
        if type(start) is not int:
            raise ValueError(f"revision {index} start must be an integer day")
        if expiry is not None and (type(expiry) is not int or expiry <= start):
            raise ValueError(f"revision {index} expiry must be a later integer day")
        if value is not None and not _label(value):
            raise ValueError(f"revision {index} value must be a label or null")


def _active(rev, day, context, key):
    if rev["key"] != key or rev["start"] > day:
        return False
    if rev.get("expiry") is not None and day >= rev["expiry"]:
        return False
    return rev["context"] in (context, "*")


def winner(revisions, day, context, key):
    """Return the revision in force, or None when nothing applies."""
    check(revisions)
    if type(day) is not int:
        raise ValueError("day must be an integer")
    if not _label(context) or not _label(key):
        raise ValueError("invalid context or key")
    best = None
    best_rank = None
    for index, rev in enumerate(revisions):
        if not _active(rev, day, context, key):
            continue
        rank = (rev["start"], index)
        if best_rank is None or rank > best_rank:
            best, best_rank = rev, rank
    return best


def resolve(revisions, day, context, key):
    """Value in force at day, or None when unset or explicitly cleared."""
    found = winner(revisions, day, context, key)
    return None if found is None else found["value"]


def merge(current, backup):
    """Restore an older snapshot into the current log.

    Revisions only the backup has are placed first. The current log stays
    after them, so a same-day clear is not overturned by an older set that
    the backup still contains. The same id keeps the current revision.
    """
    check(current)
    check(backup)
    current_ids = {rev["id"] for rev in current}
    older = [rev for rev in backup if rev["id"] not in current_ids]
    return older + list(current)


def replace_with_backup(backup):
    """Naive restore. Replaces the log and can resurrect a cleared preference."""
    check(backup)
    return list(backup)


def newest_only(revisions, day, key, honour_expiry=True):
    """The store this gate rejects: last write wins, context is ignored.

    When expiry is honoured, an expired override becomes nothing instead of
    falling back to the permanent preference underneath it.
    """
    check(revisions)
    if type(day) is not int:
        raise ValueError("day must be an integer")
    picked = None
    for rev in revisions:
        if rev["key"] == key and rev["start"] <= day:
            picked = rev
    if picked is None:
        return None
    if honour_expiry and picked.get("expiry") is not None and day >= picked["expiry"]:
        return None
    return picked["value"]


LANGUAGE = "language"
HOME = "home"
WORK = "work"

GREEK = {"id": "g", "key": LANGUAGE, "context": HOME, "start": 1, "expiry": None, "value": "Greek"}
ENGLISH = {"id": "e", "key": LANGUAGE, "context": HOME, "start": 5, "expiry": 8, "value": "English"}
CLEAR = {"id": "c", "key": LANGUAGE, "context": HOME, "start": 6, "expiry": None, "value": None}
WORK_ENGLISH = {"id": "w", "key": LANGUAGE, "context": WORK, "start": 2, "expiry": None, "value": "English"}


def main():
    override = [GREEK, ENGLISH]
    cleared = [GREEK, ENGLISH, CLEAR]
    scoped = [GREEK, WORK_ENGLISH]
    backup = [GREEK]
    checks = [
        ("expired override, day 9, home",
         resolve(override, 9, HOME, LANGUAGE), "Greek",
         newest_only(override, 9, LANGUAGE), True),
        ("override still in force, day 7, home",
         resolve(override, 7, HOME, LANGUAGE), "English",
         newest_only(override, 7, LANGUAGE), False),
        ("exclusive expiry boundary, day 8, home",
         resolve(override, 8, HOME, LANGUAGE), "Greek",
         newest_only(override, 8, LANGUAGE), True),
        ("cleared preference survives a merged day-1 backup",
         resolve(merge(cleared, backup), 9, HOME, LANGUAGE), None,
         resolve(replace_with_backup(backup), 9, HOME, LANGUAGE), True),
        ("work preference stays out of home",
         resolve(scoped, 3, HOME, LANGUAGE), "Greek",
         newest_only(scoped, 3, LANGUAGE), True),
    ]
    failed = False
    for name, got, expected, naive, naive_must_fail in checks:
        ok = got == expected and (naive != expected or not naive_must_fail)
        failed = failed or not ok
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
        print(f"     reference {got!r} | expected {expected!r} | naive {naive!r}")
    return int(failed)


if __name__ == "__main__":
    import sys
    sys.exit(main())
