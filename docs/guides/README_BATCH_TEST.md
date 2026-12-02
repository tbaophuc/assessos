# Batch test — OMR v0.4-dev + C07

Extract this patch into the existing project. It adds two Python files and this README; it does not replace existing source, thresholds or dataset files.

From the project root in PowerShell:

```powershell
python -m pytest tests -q
python -m scripts.batch_test --source synthetic --split development
```

To run all 20 synthetic cases (including the 10 holdout cases):

```powershell
python -m scripts.batch_test --source synthetic --split all
```

This is a smoke test, not the official accuracy evaluation. Viewing holdout predictions/overlays before threshold tuning compromises blind evaluation; never tune thresholds from such results. If those results inform development, regenerate an independent held-out split before C11. For the official baseline, use the existing evaluate_omr script after choosing the ground-truth policy. Default mode runs raw images through B+C. `--mode aligned` bypasses page alignment and uses B's Gaussian + Otsu preprocessing.

For Member D, place original raw images in a separate folder, e.g. `dataset/member_d/raw`. Provide the correct key for that exam (the following key path is an example, not a supplied file):

```powershell
python -m scripts.batch_test --source member_d --input-dir dataset/member_d/raw --answer-key configs/answer_key_D.json
```

A single run uses one answer key and one image mode; group images by exam and mode if needed. Inputs should be upright, same template v0.2. The existing B alignment pipeline does not guarantee orientation verification. No true Member D dataset or key is included. Scores use the supplied key, not ground truth, and are not recognition accuracy. Comparing accuracy requires human/independently labeled ground truth for both sets and consistent metrics. 

Every run creates a new timestamped directory under `outputs/batch_tests/synthetic/` or `outputs/batch_tests/member_d/`, with `summary.csv`, `run_config.json`, and a subfolder for each case containing `recognition.json`, `grading.json`, `graded_sheet.png` (or `error.json` on failure). No prior run is overwritten. Errors remain in the summary; an image-processing error returns nonzero exit status after the remaining cases have run. Synthetic uses the existing demo answer key unless `--answer-key` is supplied. No manual corrections are applied.

Verification: development raw smoke test 10/10 successful; 218 pytest tests passed, including 5 new batch tests. Holdout images were not processed for this patch. Member D mode tested with the existing B sample and deliberately invalid image, not real D data.
