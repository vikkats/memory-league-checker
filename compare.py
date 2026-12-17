"""Memory League • local paired-trace checker. Python 3.10+."""
import argparse
import json
import math
import sys

from badge import write_badge


def require(ok, message):
    if not ok:
        raise ValueError(message)


def label(x):
    return isinstance(x, str) and bool(x.strip()) and x.isprintable()


def ids(x):
    return isinstance(x, list) and all(map(label, x)) and len(set(x)) == len(x)


def validate(pair):
    require(isinstance(pair, dict), "expected a JSON object")
    for k in ("case", "expected", "target"):
        require(label(pair.get(k)), "missing or invalid " + k)
    require(ids(pair.get("forbidden")) and pair["target"] not in pair["forbidden"],
            "invalid or overlapping forbidden IDs")
    for role in ("before", "after"):
        r = pair.get(role)
        require(isinstance(r, dict), "missing " + role)
        for k in ("model", "input_hash", "settings_hash", "answer"):
            require(label(r.get(k)), "invalid " + role + "." + k)
        require(ids(r.get("context")), "invalid ordered context IDs")
        hits = r.get("ranked")
        require(isinstance(hits, list), "missing ranked list")
        seen = set()
        last = math.inf
        for hit in hits:
            require(isinstance(hit, list) and len(hit) == 2, "expected [id, score]")
            name, score = hit
            require(label(name) and name not in seen, "invalid or duplicate ranked ID")
            require(type(score) in (float, int) and math.isfinite(score) and score <= last,
                    "expected finite scores in descending order")
            seen.add(name)
            last = score


HARD = (
    "Target missing from retrieval",
    "Retrieval conflict",
    "Stale context",
    "Target missing from context",
    "Incorrect answer",
)
INFO = ("Output drift", "Changed inputs", "Ranking changed", "Recovered")


def inspect(r, pair):
    target = pair["target"]
    banned = set(pair["forbidden"])
    hits = [h[0] for h in r["ranked"]]
    rank = hits.index(target) + 1 if target in hits else None
    # A tied forbidden record conflicts even when the exporter listed it second.
    # A missing target is not "outranked"; that failure has its own flag.
    ahead = []
    if rank:
        target_score = r["ranked"][rank - 1][1]
        ahead = [name for name, score in r["ranked"] if name in banned and score >= target_score]
    leaks = [h for h in r["context"] if h in banned]
    flags = []
    if not rank:
        flags.append("Target missing from retrieval")
    if ahead:
        flags.append("Retrieval conflict")
    if leaks:
        flags.append("Stale context")
    if target not in r["context"]:
        flags.append("Target missing from context")
    if r["answer"] != pair["expected"]:
        flags.append("Incorrect answer")
    return dict(flags=flags, target_rank=rank, conflicts=ahead, leaked_ids=leaks)


def headline(signals):
    if "Recovered" in signals:
        return "Recovered"
    for name in HARD + INFO:
        if name in signals:
            return name
    return "Stable"


def compare(pair):
    validate(pair)
    a, b = pair["before"], pair["after"]
    old, new = inspect(a, pair), inspect(b, pair)
    changed = [key for key in ("context", "input_hash", "settings_hash") if a[key] != b[key]]
    output_changed = a["answer"] != b["answer"]
    signals = list(new["flags"])
    if changed:
        signals.append("Changed inputs")
    elif output_changed:
        signals.append("Output drift")
    if a["ranked"] != b["ranked"]:
        signals.append("Ranking changed")
    if old["flags"] and not new["flags"]:
        signals.append("Recovered")
    # An existing failure can hide a new offending record of the same kind.
    new_evidence = {
        "Stale context": set(new["leaked_ids"]) - set(old["leaked_ids"]),
        "Retrieval conflict": set(new["conflicts"]) - set(old["conflicts"]),
    }
    regressed = [flag for flag in new["flags"]
                 if flag not in old["flags"] or new_evidence.get(flag)]
    return dict(case=pair["case"], finding=headline(signals), signals=signals,
                before=old, after=new, changed_inputs=changed,
                model_changed=a["model"] != b["model"],
                output_changed=output_changed, ci_fail=bool(new["flags"]),
                new_leaked_ids=sorted(new_evidence["Stale context"]),
                new_conflicts=sorted(new_evidence["Retrieval conflict"]),
                regressed=regressed)


def unique_keys(items):
    result = {}
    for key, value in items:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pairs")
    parser.add_argument("--json", action="store_true", help="machine-readable report")
    parser.add_argument("--ci", action="store_true", help="exit 1 for any candidate failure")
    parser.add_argument("--regressions", action="store_true",
                        help="exit 1 for new failures or newly offending IDs unless --ci or --badge is set")
    parser.add_argument("--badge", action="store_true", help="write memory-league.svg and enable CI exit codes")
    args = parser.parse_args()
    if args.badge:
        try:
            write_badge("Pending", args.pairs)
        except (OSError, ValueError, RuntimeError) as error:
            print(f"Badge error: {error}", file=sys.stderr)
            return 2
    results, seen, n = [], set(), 0
    try:
        with open(args.pairs, encoding="utf-8") as file:
            for n, line in enumerate(file, 1):
                if not line.strip():
                    continue
                row = compare(json.loads(line, object_pairs_hook=unique_keys))
                require(row["case"] not in seen, "duplicate case ID")
                seen.add(row["case"])
                results.append(row)
        require(bool(results), "empty suite")
    except (OSError, ValueError, OverflowError, RecursionError) as error:
        where = f"near line {n}: " if n else ""
        print(f"Input error {where}{error}", file=sys.stderr)
        if args.badge:
            try:
                write_badge("Invalid", args.pairs)
            except (OSError, ValueError, RuntimeError) as exc:
                print(f"Badge error: {exc}", file=sys.stderr)
        return 2
    failed = any(row["ci_fail"] for row in results)
    regressed = any(row["regressed"] for row in results)
    if args.badge:
        try:
            write_badge("Failing" if failed else "Passing", args.pairs)
        except (OSError, ValueError, RuntimeError) as exc:
            print(f"Badge error: {exc}", file=sys.stderr)
            return 2
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        for row in results:
            print(f"{row['case']}  {row['finding']}")
            info = row["after"]
            print("     Candidate", "FAIL" if row["ci_fail"] else "PASS",
                  "| Regression", "yes" if row["regressed"] else "no",
                  "| Model", "changed" if row["model_changed"] else "same")
            print("     Baseline", ", ".join(row["before"]["flags"]) or "none")
            print("     Target rank", info["target_rank"], "| Conflicts", info["conflicts"],
                  "| Stale IDs", info["leaked_ids"])
            if row["new_leaked_ids"] or row["new_conflicts"]:
                print("     New stale IDs", row["new_leaked_ids"], "| New conflicts", row["new_conflicts"])
            print("     Signals", ", ".join(row["signals"]) or "none")
    if args.ci or args.badge:
        return int(failed)
    return int(args.regressions and regressed)


if __name__ == "__main__":
    sys.exit(main())
