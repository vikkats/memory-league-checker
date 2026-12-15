# Memory League • Paired traces v1

Python 3.10+ and its standard library are enough. Unzip and run locally.

    python3 compare.py examples.jsonl
    python3 compare.py examples.jsonl --json
    python3 compare.py examples.jsonl --ci
    python3 -B -m unittest test_compare

The five fictional examples include four deliberately failing candidates. In order, expect a retrieval conflict with stale context, a stale backfill, output drift on matched inputs, a prompt change during a model swap, and a passing control. The last example changes the model while preserving the answer. No model is called. No trace is uploaded. Reports include case and document IDs, so keep reports and logs private.

## Bring a labelled pair

Copy one JSON line per case. Keep IDs opaque and omit customer text. Use a single expected evidence ID per question. If many records are equivalent, canonicalize them upstream. These checks require your ground truth.

- `case` is a unique printable string. `expected` is the canonical correct answer as a string. Normalize free-form answers to task labels before comparison.
- `target` is the required document ID including its revision. `forbidden` lists superseded or incompatible IDs. No ID may be both.
- `before` and `after` contain the same fields. Record the deployed `model` version and normalized `answer`.
- `ranked` contains unique [ID, score] pairs from the retriever in descending order. Negate distances if smaller means closer. Include the whole candidate window being tested.
- `context` lists unique evidence IDs in prompt order after filtering, summarization and backfill. Propagate source IDs through summaries. The checker cannot see uncited text inside a summary.
- `input_hash` should be a local SHA-256 digest of the complete ordered, rendered model input including tool schemas, history and evidence. `settings_hash` should cover decoding parameters, seeds and relevant runtime configuration apart from the model label. Use identical deterministic serialization on both sides. The provided digests are synthetic. Fingerprint accuracy is up to the exporter.

## Read the report

The first line names the main finding. JSON includes all candidate signals, baseline and candidate failures, target rank, conflicting IDs, leaked IDs and input differences. A forbidden item above the target triggers a conflict even when later filtered. A forbidden ID in the final prompt triggers a stale-context finding even when the answer looks right. Missing evidence and wrong answers also fail the candidate.

When the input, ordered IDs and settings match, a different answer is marked as output drift. Check `model_changed` and repeat matched trials to distinguish model changes from sampling noise. Changed inputs prevent an isolated drift claim. The tool does not evaluate semantic similarity or prove causation.

With --ci or --badge the exit code is 1 for any candidate failure, including failures already present in the baseline. A changed input alone is informational. A passing suite exits 0. Malformed input exits 2 with or without --ci. Do not use the deliberately failing fixture suite as a production gate.
