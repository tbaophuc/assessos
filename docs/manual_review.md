# C09 - Manual review

C04 produces machine readings; C06 scores them. C09 accepts explicit teacher decisions, keeps the original data and calls C06 again. No automatic correction, database or Streamlit UI is added.

## API for A/D

```python
from core.review import crop_question_row, apply_corrections, review_and_regrade

crop = crop_question_row(aligned, template, 20)
corrections = {20: {'answer': 'D', 'status': 'VALID', 'reason': 'Inspected original mark'}}
result = review_and_regrade(raw, corrections, key, config['grading'], template=template)
```

- `validate_corrections(corrections, total_questions)` normalizes integer or canonical decimal string question keys; rejects collisions, unknown fields and invalid decisions. `load_corrections(path, total_questions)` additionally rejects duplicate JSON keys.
- `apply_corrections(recognitions, corrections, *, template)` returns `(effective_recognitions, audit)`; input records are not mutated. Review can correct any machine status, including VALID. An unchanged decision can also be explicitly recorded with a reason.
- `review_and_regrade(recognitions, corrections, answer_key, grading_config, *, template)` returns raw_recognitions, effective_recognitions, corrections, original_grade, grade. Both grade objects retain C06 field names, using the 0.4 binary grading semantics. Always pass original recognition and the cumulative dictionary of current decisions for this submission; this module does not merge events or persist history. Use the same answer key/version when regrading. D stores the submission ID, key/version, raw data and each audit event; A/D supply trusted optional string fields reviewer_id and reviewed_at. C checks these are nonempty strings, not identity or timestamp authenticity.
- Correction requires answer, status and nonblank reason. VALID requires A/B/C/D; BLANK and MULTIPLE require null. UNCERTAIN cannot be used as a correction; leave it out if unresolved. Empty corrections are allowed. All UNCERTAIN questions count as WRONG with zero points until optionally corrected. A final score is always available; needs_review is only a suggestion.
- Effective records preserve the original measured fill_ratios, marked_choices and margin. These fields are machine evidence, not the teacher's revised marks. Use answer/status/needs_review for effective decisions and corrections for audit. Never feed effective records back to the classifier as raw observations.
- `crop_question_row(aligned_image, template, question, *, padding=3)` uses one-based question number. Returns a grayscale or BGR uint8 copy of all four outer bubbles, using their actual center coordinates and ceil(outer_radius_px) + padding; bounds are clipped to the image. Default padding is 3 px, subject to visual testing on filled sheets. C does not enhance or rescale the crop. A may enlarge it for display and show A-D and measured ratios separately. B v0.2 yields 37 px high crops with slightly variable widths. Caller supplies the matching aligned image, verifies alignment and template version. Pixel dimensions alone cannot verify sheet identity. No question number label is guaranteed within the crop.

## CLI

```powershell
python -m pytest tests -q
python scripts/demo_omr.py --answer-key configs/answer_key.json --corrections configs/corrections_demo.json
python scripts/demo_omr.py output_b05/binary.png --mode binary --aligned-image output_b05/aligned.png --answer-key configs/answer_key.json --corrections configs/corrections_demo.json
```

The demo corrections file is an intentionally artificial override of question 20 on B's blank sheet, not an inference about its answer. It tests regrading from 0 to 0.5. Do not apply this file to actual submissions. Use an empty JSON object `{}` with --corrections to export crops of uncertain questions without changing answers. Binary inputs require the matching aligned image to enable review. The CLI exports crops for all corrected and originally uncertain questions, and keeps the original recognition and grade JSON output paths; review results go to outputs/review/results.json. Outputs are demo files overwritten per run (old crop files may remain). A/D handle per-submission storage in production.

Error code INVALID_CORRECTIONS is added; existing validation codes are unchanged. Real marked photos, A UI integration and D persistence are not yet tested.
