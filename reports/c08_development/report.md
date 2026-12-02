# C08 — Development threshold experiment

Date: 2026-11-22. Policy: intent. Synthetic Development only, 10 paired cases,
200 questions per mode. Holdout not evaluated. No active configuration changes.

## Method

`python -m scripts.tune_thresholds` replays the original C07 archived ratios
through the actual classifier. Baseline predictions must reproduce exactly.
The script accepts only dev_01..dev_10, 20 questions each, correct mode and intent
policy. It does not open dataset images or Holdout labels. Outputs are created
exclusively, so rerunning refuses to overwrite the existing experiment directory.

Grid: blank = .02/.04/.06/.08/.10/.12/.15; fill = .15/.20/.25/.30/.35/.40/.45;
margin = .05/.10/.15/.20/.25. Excluding blank >= fill leaves 240 candidates.
An eligible candidate cannot reduce exact matches or increase incorrect VALID
predictions in either mode. Rank by raw matches, fewer raw incorrect VALIDs,
fewer aligned incorrect VALIDs, aligned matches, then distance from baseline.
This is the best eligible candidate in this grid, not a global optimum.

## Result

Candidate: blank_threshold=.08, fill_threshold=.30, min_margin=.15.

| Metric | Raw baseline | Raw candidate | Aligned baseline | Aligned candidate |
|---|---:|---:|---:|---:|
| Exact matches / 200 | 195 | 196 | 195 | 195 |
| Exact accuracy | 97.5% | 98% | 97.5% | 97.5% |
| Incorrect VALID predictions | 1 | 0 | 0 | 0 |
| UNCERTAIN | 10 | 11 | 10 | 10 |
| Pipeline errors | 0 | 0 | 0 | 0 |

Raw dev_04 question 9 changes VALID(A) → UNCERTAIN, matching intent. Its ratios
are approximately A=.9931, B=.0969, C=D=0. The lower blank threshold correctly
recognizes the secondary trace as ambiguous. This improves recognition status,
not necessarily the numerical grade: C's policy still grades UNCERTAIN as WRONG.

Three missed light marks have all four binary ratios zero in both modes:
dev_01 Q14, dev_02 Q19, dev_07 Q13. Threshold-only recognition cannot recover
their intended choices from identical zero features. Aligned dev_04 Q8 and
dev_05 Q18 retain only .0346 and .0277 respectively. Raw dev_04 Q8 retains .2076
but remains UNCERTAIN. Lowering fill globally did not win under the specified
non-regression criteria. Further investigation requires preprocessing/real-paper
evidence and coordination with B, not relabelling examples.

## Verification and limits

Reprocessed Development images through the unchanged evaluator and classified
their fresh ratios with the candidate: predictions agree exactly with cached
grid results in both modes (`fresh_verification.json`). Active omr.json remains
byte-identical to archived C07 config. Full suite: 231 passed, 1 pre-existing
B reference equality failure. Three new tests cover tuning metrics and failure
denominators. Original B/D code, template, grading and reference images unchanged.

Artifacts: grid.csv, summary.json, candidate_config.json, raw_selected.csv,
aligned_selected.csv and fresh_verification.json. Source CSV and script SHA-256
hashes are recorded in summary.json. The C07 archive retains environment and
image/config hashes. No independent validation is claimed: these results were
selected on the same Development cases used for tuning, from one synthetic
background. Raw/aligned share labels; do not pool their denominators.

Recommendation: approve the candidate before promoting it to active config.
Then assign a new configuration version, lock the exact artifact and conduct
C11 once on Holdout. Do not repeatedly use Holdout to select new thresholds.
