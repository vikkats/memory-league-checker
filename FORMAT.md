# Memory League • Paired traces v1

Python 3.10+ and its standard library are enough. Unzip and run locally.

    python3 compare.py examples.jsonl
    python3 compare.py examples.jsonl --json
    python3 compare.py examples.jsonl --ci
    python3 compare.py examples.jsonl --regressions
    python3 resolve.py
    python3 -B -m unittest

The five fictional examples include four deliberately failing candidates. In order, expect a retrieval conflict with stale context, a stale backfill, an incorrect answer on matched inputs (output drift is a signal), an incorrect answer after a prompt change, and a passing control. The last example changes the model while preserving the answer. The text report says the model changed. No model is called. No trace is uploaded. Reports include case and document IDs, so keep reports and logs private.

## Bring a labelled pair

Copy one JSON line per case. Keep IDs opaque and omit customer text. Use a single expected evidence ID per question. If many records are equivalent, canonicalize them upstream. These checks require your ground truth.

- `case` is a unique printable string. `expected` is the canonical correct answer as a string. Normalize free-form answers to task labels before comparison.
- `target` is the required document ID including its revision. `forbidden` lists superseded or incompatible IDs. No ID may be both.
- `before` and `after` contain the same fields. Record the deployed `model` version and normalized `answer`.
- `ranked` contains unique [ID, score] pairs from the retriever in descending order. Negate distances if smaller means closer. Include the whole candidate window being tested.
- `context` lists unique evidence IDs in prompt order after filtering, summarization and backfill. Propagate source IDs through summaries. The checker cannot see uncited text inside a summary.
- `input_hash` should be a local SHA-256 digest of the complete ordered, rendered model input including tool schemas, history and evidence. `settings_hash` should cover decoding parameters, seeds and relevant runtime configuration apart from the model label. Use identical deterministic serialization on both sides. The provided digests are synthetic. Fingerprint accuracy is up to the exporter.

## Read the report

The first line names the main finding. A hard failure outranks score noise and input changes. JSON includes candidate signals, baseline flags, `regressed` (new failure categories or categories with newly offending IDs), `new_leaked_ids`, `new_conflicts`, target rank, conflicting IDs, leaked IDs and input differences. A forbidden item that outranks or ties the target is a conflict even when later filtered. A missing target is not also called a conflict. A forbidden ID in the final prompt triggers a stale-context finding even when the answer looks right. Missing evidence and wrong answers also fail the candidate.

When the input, ordered IDs and settings match, a different answer is marked as output drift. Check `model_changed` and repeat matched trials to distinguish model changes from sampling noise. Changed inputs prevent an isolated drift claim. The tool does not evaluate semantic similarity or prove causation.

With --ci or --badge the exit code is 1 for any candidate failure, including failures already present in the baseline. Strict options take precedence. With --regressions alone the exit code is 1 only for flags in `regressed`. A changed input alone is informational. A passing suite exits 0. Malformed input exits 2. A missing file is an input error without a line number. Do not use the deliberately failing fixture suite as a production gate.

`resolve.py` is the preference log. Resolve at day `d` as the newest active revision whose start is at most `d` and whose expiry is absent or greater than `d`, in the requested context or in `*`. A null value is a clear and beats older sets. `merge` restores a backup by id and places backup-only revisions before the current log. A same-day clear therefore stays ahead of an older set from that backup. Replacing the log with the backup is the failure the clear case is there to catch.
