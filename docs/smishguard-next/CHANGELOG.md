# Changes

## 0.3.0, December 2, 2026

- Disable hosted-model inference in the UI, CLI, service, and legacy adapter.
- Promote the local ham/spam/smishing prediction and add a local NLP walkthrough with tokens, bigrams, class log scores, and exact winner-versus-runner-up feature contributions.
- Allow selecting a compatible locally trained JSON model with SMISHGUARD_MODEL_PATH. Preserve the shipped model weights and separate its prediction from programmed security evidence.
- Keep remote URL scans optional, separately consented, and off by default. Local and synthetic modes need no API key.

## 0.2.1, December 2, 2026

- Filter bare domains using the offline public suffix snapshot and exclude dotted titles/prose, including `Mr.Smith` and `sure.thanks`. Explicit and disguised HTTP URLs remain available for screening.
- Match brand names at hostname label/hyphen boundaries. `purchase-orders.com` and `pineapple.com` no longer imply Chase/Apple impersonation. Spoofed brand labels and lookalike hints remain evidence.
- Add cautious warnings for a parent-directed new-number/lost-phone opener and a toll payment demand containing a link. A warning requests independent verification; it does not confirm fraud. No blanket `.io` block is introduced.
- Bundle the curated training CSV and optional training requirements. Reproduction writes to a separate directory by default and preserves the shipped model.
- Provide complete project-local Windows and macOS/Linux commands, an instructor-facing README.txt, and actionable missing-dependency/data errors.
- Label the inherited 96.36% result as a single random stratified holdout with exact normalized duplicates removed. A near-duplicate-grouped result is not yet reproduced or claimed here; the grouping procedure, split, and measured output are required before presenting that comparison.

Regression tests cover positive detection and legitimate counterexamples. Test/synthetic-scenario pass rates are development checks, not detection accuracy on real messages.
