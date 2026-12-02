# Refactor regression report — v0.4-dev r1

Baseline: merge C02–C04, C06, C09, C10, Policy_04 in order; 171/171 tests passed (0.96s). After refactor: 200/200 tests passed (171 unchanged cases + 29 newly added cases). See regression_test_log.txt for final run. Timing is environment-specific, not per-sheet speed.

## Changes

- Shared image, dimensions, binary, JSON duplicate-key, metadata and radius validation in `core/validation.py`; removed duplicated implementations from C modules. Retained legacy `_validate_dimensions` and `_check_binary` aliases where used previously.
- `inner_mask_ratio` no longer required; valid legacy values accepted (still validate if supplied). Reject zero blank threshold; keep 0.10/0.30/0.15 defaults. Validate positive finite outer radius at template entry.
- `core/integration.py` adds strict caller-verified alignment flag and template identifiers; no change to B or existing public APIs. Missing or mismatched metadata and unconfirmed alignment fail explicitly.
- CLI split into argument parsing, image loading, JSON/image saving and main pipeline. Missing, empty and corrupt images now fail with INVALID_IMAGE rather than reaching B's image processing. Raw B errors are reported as ALIGNMENT_FAILED.
- Development dependency file adds pytest without modifying B's requirements.

## Comparison evidence

| Case | Before and after (correct/wrong) | Final score |
|---|---|---|
| Original B blank sheet | 0/20 | 0.0 |
| Blank with one artificial correction | 1/19 | 0.5 |
| Synthetic mixed sheet before review | 4/16 | 2.0 |
| Synthetic mixed sheet after review | 5/15 | 2.5 |

Compared four JSON outputs by parsed value equality, and three PNG outputs by byte equality. All matched. The exact per-file comparisons and hashes are recorded in before_after.json. All 13 original B files matched byte-for-byte with the uploaded B ZIP. The new suite covers legacy/new config equivalence, zero blank threshold, malformed/missing radius, strict integration and malformed image files. Manual CLI check on invalid image returned INVALID_IMAGE and exit code 1.

## Known boundaries

No real filled exam dataset, no calibration or real accuracy claim. A/B must verify orientation, alignment, template and submission identity; strict metadata checks cannot detect a flipped sheet from pixels. Demo output files are fixed paths and may overwrite previous runs; production A/D must isolate submissions. Old `wrong` semantics from before v0.4 require consumer migration; optional review never blocks the final score. C05 production integration, dataset evaluation and remaining report tasks are not complete.
