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


def inspect(r, pair):
    target = pair["target"]
    banned = set(pair["forbidden"])
    hits = [h[0] for h in r["ranked"]]
    rank = hits.index(target) + 1 if target in hits else None
    ahead = [h for h in hits[:rank-1 if rank else len(hits)] if h in banned]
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
    finding = next((f for f in signals if f != "Incorrect answer"),
                   "Incorrect answer" if signals else "Stable")
    return dict(case=pair["case"], finding=finding, signals=signals,
                before=old, after=new, changed_inputs=changed,
                model_changed=a["model"] != b["model"],
                output_changed=output_changed, ci_fail=bool(new["flags"]))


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
        print(f"Input error near line {n}: {error}", file=sys.stderr)
        if args.badge:
            try:
                write_badge("Invalid", args.pairs)
            except (OSError, ValueError, RuntimeError) as exc:
                print(f"Badge error: {exc}", file=sys.stderr)
        return 2
    failed = any(row["ci_fail"] for row in results)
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
            print(row["case"], " ", row["finding"])
            info = row["after"]
            print("     Target rank", info["target_rank"], "| Conflicts", info["conflicts"],
                  "| Stale IDs", info["leaked_ids"], "| Candidate", "FAIL" if row["ci_fail"] else "PASS")
            print("     Signals", ", ".join(row["signals"]) or "none")
    return int((args.ci or args.badge) and failed)


if __name__ == "__main__":
    sys.exit(main())
