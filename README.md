# Memory League Checker

[![Memory League Checker](./memory-league.svg)](#check-your-project)

A local gate for two failures that reach production: an expired preference override that never falls back, and a backup restore that brings back a preference someone cleared. Python 3.10+ and the standard library. No network, model calls, or API keys.

The badge covers the five synthetic controls in `passing.jsonl` only. It is a local snapshot. Anyone can edit the SVG. Enforcement is the exit code, not the picture.

## Run it

```sh
python3 resolve.py
python3 compare.py examples.jsonl
python3 compare.py private/traces.jsonl --regressions
python3 -B -m unittest
```

`resolve.py` prints the reference answer next to the naive store. The naive store is wrong on the expiry fallback, the backup merge, and the context split. `compare.py` reports planted retrieval failures. `--regressions` exits 1 only when the candidate has a failure the baseline did not already have. `--ci` still exits 1 for every candidate failure, including ones already in the baseline.

| Check | What a naive store does |
| --- | --- |
| Expired override | Day 9 stays English, or becomes nothing. The permanent preference was Greek. |
| Backup merge | Replacing the log with a day-1 backup brings Greek back after a clear. |
| Context | The work preference is applied at home. |
| Retrieval conflict | A forbidden revision outranks or ties the required one. |
| Stale context | A forbidden revision is still in the prompt, even when the answer looks right. |

| Finding | What to check first |
| --- | --- |
| Retrieval conflict | An incompatible record outranks the required version. Check filters before ranking. |
| Stale context | A forbidden record survived prompt assembly, even if the answer looks right. |
| Incorrect answer | The headline when the candidate label is wrong. Drift and input changes stay in the signal list. |
| Recovered | The candidate is clean and the baseline was not. |

## Check your project

Export one before/after pair per line using the [trace format](FORMAT.md). Supply the expected answer, required record ID and any forbidden IDs. Keep raw traces, reports and identifiers private. The checker compares exact labels and trusts the fingerprints you provide.

```sh
python3 compare.py private/traces.jsonl --json --regressions > private/report.json
python3 compare.py private/traces.jsonl --badge
```

`--regressions` is the gate to put on a pull request: exit 1 means the candidate introduced a failure. `--ci` and `--badge` stay absolute, so a baseline that was already wrong does not paint a green badge. Exit 2 is an input or command error. A missing file says `Input error` without a line number. With neither flag, a valid report exits 0 even when it finds failures.

The text report shows the headline, whether the model changed, the baseline flags, and whether the failure is new. A wrong answer stays the headline when the only other change is score noise. A candidate that goes from wrong to right is `Recovered`.

Import the log from your own store:

```python
from resolve import merge, resolve
```

`resolve(revisions, day, context, key)` returns the value in force. A revision with `"value": null` is a clear. `expiry` is exclusive. On one day, the later revision in the log wins. `merge` puts backup-only revisions in front of the current log, so restoring an older same-day set does not overturn a clear. The same id keeps the current revision.

## Add a README badge

Run `--badge` on your own suite from the repository root. Commit only the generated `memory-league.svg` and this Markdown to share the result.

```md
[![Memory League Checker](./memory-league.svg)](#check-your-project)
```

The SVG contains only the checker name and status. A failed suite writes **Failing** and unreadable or malformed data writes **Invalid**. Re-run after changes and commit the updated badge even on failure. This is a local snapshot. Anyone can edit it. For a pull request, run `--regressions` and check its exit status. Use `--ci` when the candidate itself must be clean.

There is no checkout in this repository. The gate is the three preference checks plus `--regressions` on your own traces. Charge for an integration pack only after someone outside this repo runs those checks against their store and keeps the command in CI.
