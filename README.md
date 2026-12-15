# Memory League Checker

[![Memory League Checker](./memory-league.svg)](https://memory-league.abracadabra0.chatgpt.site/#kit)

Catch memory regressions before you ship a new retriever, prompt or model. Compare two labelled traces locally with Python 3.10+ and the standard library. No network, model calls or API keys.

**The badge above covers the five synthetic controls in `passing.jsonl`.** It records the last committed run of that suite.

## Run it

```sh
python3 compare.py examples.jsonl
python3 compare.py passing.jsonl --badge
python3 -B -m unittest
```

The first command shows four planted failures and a clean control. The second runs the clean suite and writes a GitHub-ready SVG. Run the tests to check the detector itself.

| Finding | What to check first |
| --- | --- |
| Retrieval conflict | An incompatible record outranks the required version. Check filters before ranking. |
| Stale context | A forbidden record survived prompt assembly, even if the answer looks right. |
| Output drift | The output label changed on matched inputs. Repeat trials to measure consistency. |
| Changed inputs | Check context order, prompt and settings before blaming the model. |

## Check your project

Export one before/after pair per line using the [trace format](FORMAT.md). Supply the expected answer, required record ID and any forbidden IDs. Keep raw traces, reports and identifiers private. The checker compares exact labels and trusts the fingerprints you provide.

```sh
python3 compare.py private/traces.jsonl --json --ci > private/report.json
python3 compare.py private/traces.jsonl --badge
```

With `--ci` or `--badge`, exit **0** means all candidate checks passed, **1** means at least one failed and **2** indicates an input or command error. With neither flag, a valid report exits 0 even if it finds failures.

## Add a README badge

Run `--badge` on your own suite from the repository root. Commit only the generated `memory-league.svg` and this Markdown to share the result.

```md
[![Memory League Checker](./memory-league.svg)](https://memory-league.abracadabra0.chatgpt.site/#kit)
```

The SVG contains only the checker name and status. A failed suite writes **Failing** and unreadable or malformed data writes **Invalid**. Re-run after changes and commit the updated badge even on failure. This is a local snapshot. Anyone can edit it. For automated enforcement, run `--ci` and check its exit status in your build.

[Try the arena](https://memory-league.abracadabra0.chatgpt.site/#arena) · [See the four-way release check](https://memory-league.abracadabra0.chatgpt.site/#release)
