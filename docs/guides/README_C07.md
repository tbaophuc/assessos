# C07 — Synthetic dataset setup

Patch for OMR B+C v0.4-dev. Extract into the existing project root. No original files are replaced. Python, NumPy, OpenCV and pytest are already used by the project.

## Dataset

20 synthetic cases based on B's `output_b05/aligned.png` and template v0.2. Each case has an aligned grayscale image (1200×1700) and a camera-like grayscale version (1440×1940) on a dark background. Thus 20 cases, 40 PNG files, 400 unique question labels, not 40 independent cases. Images are generated with two fixed seeds (20261120 and 20261121) in separate splits. Each split contains 10 cases, two per profile: clean, perspective, lighting, blur_noise, combined. Marks are generated independently of recognition thresholds: dark, light, offset, blank, multiple, erased_blank, erased_other and ambiguous. Erasure is a light simulated residue, not an actual pencil erasure. No student data or ID marks are generated.

`dataset/manifest.csv` maps case IDs to paired images. `dataset/ground_truth.csv` contains both candidate label policies; choose one before evaluating and retain it for C08/C11:

- `intent`: deliberate single marks are VALID including light/offset marks; an erased-only mark is BLANK, a residual mark beside a deliberate mark remains VALID; explicitly ambiguous secondary partial marks are UNCERTAIN.
- `strict`: light and erased scenarios are additionally labeled UNCERTAIN by design, not by measured fill ratios. This is a conservative review convention, not an independent human diagnosis.
- Both policies: blank remains BLANK and deliberate multiple marks remain MULTIPLE.

The recommended intent policy measures recovery of intended marks rather than agreement with a deliberately cautious review convention. Neither policy constitutes human-labeled validation. Freeze the policy before evaluation; do not change it to improve measured accuracy.

## Commands (PowerShell, project root)

```powershell
python -m pytest tests -q
```

Already-generated PNGs and CSVs are included. Regeneration is optional, and overwrites the matching generated dataset filenames:

```powershell
python -m scripts.generate_test_data
```

After choosing the label policy, run the baseline on development only (example for intent):

```powershell
python -m scripts.evaluate_omr --label-policy intent --mode raw
python -m scripts.evaluate_omr --label-policy intent --mode aligned
```

`raw` uses B's `process_sheet` followed by C. `aligned` bypasses page detection/rectification and uses B's Gaussian + Otsu preprocessing, then C. The aligned version has no added camera distortion, lighting or blur, so the difference is not a pure measure of alignment error. Both modes use the same 200 development labels and should be reported separately, not pooled. Output `reports/recognition_v1.csv`, `reports/recognition_v1_summary.json`, and `_aligned` equivalents. A match needs both status and answer (including null for nonVALID). An image-processing failure counts as 20 unmatched questions, with an error field; it is not silently excluded. No correction or grading is involved. No official baseline measured at setup; no holdout recognition until C11. The updated test suite includes smoke tests with a separate seed and a mocked evaluator I/O test.

## Limitations

One blank background/template, synthetic marks, only near-upright perspective, limited lighting/noise/blur ranges. No paper texture variability, phone optics, real erasures, real student markings, orientation errors or physical image capture. A held-out synthetic split with different seeds is not external validation on real paper. Keep 0.4-dev thresholds unchanged for baseline. Any later tuning uses development only. Store baseline reports before modifying threshold config or rerunning, as the script overwrites its own mode's report files.
