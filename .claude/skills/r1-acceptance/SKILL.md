---
name: r1-acceptance
description: Run the Release 1 acceptance suite (R1-01 to R1-29) against fresh demo data and report pass/fail per case. Use before a PR or after touching uploads, reconciliation or roles.
---

1. `python samples/make_samples.py` to rebuild the sample files.
2. `bash scripts/test.sh -v -k r1_` and collect results.
3. Report a table: case, result, and for a failure the assertion that failed.
4. If anything fails, hand the failure to the **planner** agent before fixing.
