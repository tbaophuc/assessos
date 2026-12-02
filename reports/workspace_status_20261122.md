# Workspace verification and C07 baseline — 22 November 2026

## C05 status

New-submission adapter is implemented. SQLite stores maximum fill ratio; JSON
retains raw recognition, metadata, config, template, key and grade. Demo key only
for smoke tests. Review updates/history and Member A integration remain pending.
Original D files remain byte-identical to the provided ZIP; original B/C files
and configurations were not modified. Source backups are under `backups/`.
Latest suite: 228 passed, 1 pre-existing failure; 11 adapter tests passed.

## B reference mismatch investigation

Environment: OpenCV 5.1.0, NumPy 2.4.6. Current sample alignment differs from
`output_b05/aligned.png` at 67,813 pixels, maximum absolute grayscale difference 6.
Binary differs from `output_b05/binary.png` at 226 of 2,040,000 pixels.
None of those differences intersects any of the 80 answer ROIs. Both yield
20 BLANK results; the current sample grades 0/10 with the demo key.

Applying current Gaussian 3x3 + Otsu to the stored aligned image reproduces
the stored binary exactly (Otsu threshold 173). Thus the observed discrepancy
already exists at alignment output, not in preprocessing of the same aligned
pixels. Changing Gaussian border mode does not change this result.
Disabling OpenCV optimizations still produces 226 binary differences; it does
not resolve the mismatch. Current detected corners, ordered TL/TR/BR/BL, are
(240,70), (1130,240), (1020,1640), (50,1390). A remap using the current homography
also differs from reference at 67,813 pixels.

The original reference-generation environment and homography are unavailable.
A version/interpolation difference is a hypothesis, not an established cause.
No source B, fixture or test assertion was changed. The exact equality failure
remains visible. Ask B for the original generation code/environment or reproduce
in that environment before deciding whether a reference update is justified.

## C07 Development results

Policy: intent. Original config 0.4-dev (blank .10, fill .30, margin .15).
Commands: `python -m scripts.evaluate_omr --label-policy intent --mode raw`
and the same command with `--mode aligned`.

| Metric | Raw | Aligned |
|---|---:|---:|
| Cases / labelled questions | 10 / 200 | 10 / 200 |
| Exact status-and-answer matches | 195 | 195 |
| Exact accuracy | 97.5% | 97.5% |
| Failed sheets | 0 | 0 |
| Predicted UNCERTAIN | 10 (5%) | 10 (5%) |
| Incorrect predictions labelled VALID | 1 | 0 |

Aligned errors: five light marks became BLANK. Raw errors: three light marks
became BLANK, one light mark became UNCERTAIN, and one ambiguous mark became
VALID (dev_04 question 9). Equal aggregate accuracy hides different errors.

Baseline artifacts and config snapshots are in `c07_baseline_20261122/`.
`provenance.json` records versions, input/config/evaluator SHA-256 hashes,
confusion counts and individual mismatches. Root report CSVs are also populated;
keep the archived baseline before running an evaluator that overwrites them.

Only Development was evaluated. Holdout was not processed or inspected for
predictions. No thresholds or labels were changed. These are paired synthetic
cases and the two modes share labels; do not pool them into 400 independent
questions. The raw/aligned difference includes simulated capture conditions,
not only alignment error. These results do not measure real-paper accuracy.

Next: inspect Development ratios and preprocessing for light/ambiguous marks
before proposing C08 changes; preserve this baseline and keep Holdout reserved.
