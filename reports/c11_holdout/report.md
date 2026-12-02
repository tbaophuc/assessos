# C11 — synthetic Holdout evaluation, 2026-11-22

## Provenance correction discovered during folder audit

Existing batch `outputs/batch_tests/synthetic/20261121_000630_147792` contains
run_config.json with split=all and successful hol_01..hol_10 rows in summary.csv.
Thus Holdout had already been processed before C11. Whether anyone used these
earlier predictions for tuning is unknown; prior claims of untouched Holdout
are not supported. C11's measured counts and locked-config run remain valid,
but a previously unexposed blind test cannot be certified. Preserve this batch
as provenance; use a new independent set if guaranteed blind evaluation is needed.

Approved C08 candidate promoted to active config version `0.4-c08-locked`:
blank=.08, fill=.30, margin=.15. Grading, template and B/D source unchanged.
Configuration, evaluator/core code and input hashes were recorded in lock.json
before predictions. All hashes were rechecked unchanged after both modes.

Command: `python -m scripts.evaluate_holdout`. The runner refuses to overwrite
the existing output directory. Evaluation used intent labels and 10 Holdout
cases (200 questions per mode), without tuning from these predictions.

| Metric | Raw | Aligned |
|---|---:|---:|
| Exact status-and-answer matches | 195/200 | 195/200 |
| Exact accuracy | 97.5% | 97.5% |
| Failed sheets | 0 | 0 |
| Incorrect VALID predictions | 0 | 0 |
| Predicted UNCERTAIN | 12 (6%) | 11 (5.5%) |
| Expected VALID predicted BLANK | 3 | 4 |
| Expected VALID predicted UNCERTAIN | 2 | 1 |

Development with this candidate was raw 196/200 and aligned 195/200. Holdout
is reported separately, never pooled with Development or across paired modes.
The remaining five mismatches per mode are false rejection/uncertainty of
expected VALID answers. No parameter changes were made after seeing results.

This is synthetic evaluation with different seeds but the same background and
generation method. It is not independent real-paper validation or a guarantee
of production accuracy. Earlier history before this session cannot independently
establish Holdout blindness; this run follows the handoff's stated untouched
Holdout status and the Development-only C07/C08 work in this session.

Raw evaluation took about .289 seconds and aligned .125 seconds for 10 images
on this environment, including evaluator loading/work. These are single-run
wall times, not a production throughput benchmark.

Files: locked_config.json, lock.json, raw.csv, aligned.csv, per-mode summaries,
and completed.json. Full suite after active config promotion: 231 passed,
1 known pre-existing B reference equality failure. C11 results do not resolve
orientation verification, real-paper faint marks, A integration or review history.

Next: document the algorithm and evidence (C12/C13); obtain A source and correctly
labelled real Form20 sheets for integration and external evaluation. If these
Holdout errors later guide tuning, this set is no longer a blind final test.
