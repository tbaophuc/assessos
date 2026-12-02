# OMR API Contract — Member C (C01)

**Contract version:** 0.4 (binary grading, optional review; structural refactor r1)  
**Status:** B v0.2 template adopted by C. Recognition and grading implemented; A/D integration and filled-sheet calibration pending.

## 1. Scope

Recognize and grade a fixed 20-question A/B/C/D answer sheet. Python, OpenCV and NumPy; no AI model. Configuration-driven design. C does not align photographs, implement the web interface or persist records. B aligns the sheet, A orchestrates the calls and D stores results and manages evaluation datasets.

## 2. Image contract: B → C

- B supplies successful alignment status, a NumPy uint8 aligned image, explicit image_mode, template_id and template_version. Reject a failed alignment before recognition. Correct orientation and correspondence to the full template are required; shape alone does not prove alignment.
- Reference dimensions: width=1200, height=1700; NumPy shape (1700,1200) for one channel, (1700,1200,3) for BGR. Read dimensions from the template, not hard-coded constants.
- image_mode: `bgr` (3 channels), `gray` (1 channel), `binary` (1 channel, ink=0, paper=255), or `binary_inv` (1 channel, values exactly 0/255). Ink=255 and paper=0 in binary_inv.
- Adapter converts BGR to grayscale, then thresholds as needed; binary_inv passes validation without thresholding again; binary is validated and inverted. Adapter never guesses polarity, silently resizes or aligns. The threshold method and parameters for conversion from BGR/gray are still to be coordinated with B and calibrated. Prefer B's supplied binary with image_mode="binary"; the adapter inverts it.
- Integration caller must supply and verify both template ID and version against the active configuration before recognition. A matching ID/version does not independently verify actual image layout.

## 3. Template contract (`configs/sheet_template.json`)

Use B's original Form20_EN_6SBD_AD v0.2 JSON without modifying geometry. Dimensions: aligned_image.width and aligned_image.height (the adapter also accepts legacy image_width/image_height). layout.question_count and layout.choice_order define ordering. bubble.roi_type = inner_square; bubble.roi_side_px = 17. Each questions entry has number and choices; each bubble has center_xy and roi_xywh. Example from B, question 1 A: center_xy=[430,1058], roi_xywh=[422,1050,17,17].

Require complete questions 1..N, A/B/C/D, positive odd square dimensions, a positive finite outer_radius_px, correct centers, in-bounds and non-overlapping ROIs. Pixel origin is top left. Read questions in numeric order. Do not regenerate or overwrite B's template. Geometry changes require version changes and retesting.

## 4. Recognition configuration (`configs/omr.json`)

Development defaults only: blank_threshold=0.10; fill_threshold=0.30; min_margin=0.15. Require 0 < blank_threshold < fill_threshold <= 1 and 0 < min_margin <= 1. Reject nonfinite values and booleans. Legacy inner_mask_ratio is optional; if present it must still be finite and strictly between 0 and 1, but it is ignored for recognition. Tune only on the development split; lock config before independent evaluation.

### Fill fraction (C02–C03)

Extract the inner square using image[y:y+h, x:x+w]. B v0.2 uses 17×17 = 289 pixels. Count nonzero pixels in the normalized binary (ink=255), divided by ROI size. No extra circular mask. inner_mask_ratio has been removed from the default config; existing valid legacy configs remain supported. Do not round ratios before classification. Validate blank and filled real sheets before calibrating thresholds.

### Conservative decision (C04)

Let r1 and r2 be the highest and second-highest fill ratios. margin = r1 - r2. A strong mark has ratio >= fill_threshold. Weak/marginal mark has blank_threshold <= ratio < fill_threshold. A clear blank has ratio < blank_threshold. Apply in this order:

1. At least two strong marks → MULTIPLE.
2. All four ratios < blank_threshold → BLANK.
3. No strong mark (but at least one marginal mark) → UNCERTAIN.
4. Exactly one strong mark and any other ratio >= blank_threshold → UNCERTAIN.
5. Exactly one strong mark, no other marginal marks, but margin < min_margin → UNCERTAIN.
6. Otherwise → VALID, with the strong choice as answer.

Equality at either threshold belongs to the higher region. Equality at min_margin passes (allow 1e-12 floating-point tolerance for the margin comparison). `marked_choices` contains strong marks only, ordered A/B/C/D; it is not a claim about every visible mark. `margin` is a heuristic separation measure, not a calibrated probability. With default thresholds, the margin condition is redundant after the conservative secondary-mark check (gap > 0.20); retain it for other calibrated configurations.

## 5. Recognition API: C → A/D

Recognition signatures (Python, in-process functions, not HTTP endpoints):

```python
prepare_omr_input(image, image_mode, template, *, preprocessing_config=None) -> np.ndarray
answer_centers(template, question_index) -> dict
extract_roi(binary_image, roi_xywh) -> np.ndarray
fill_fraction(roi) -> float
classify_answer(question, fill_ratios, recognition_config) -> dict
recognize_answers(binary_image, template, recognition_config, *, template_id=None, template_version=None) -> list[dict]
```

`question_index` is zero-based; records and template question numbers are one-based. `recognition_config` is the `recognition` subsection of omr.json. `answer_centers` returns choice-to-bubble geometry, with center_xy and roi_xywh. `recognize_answers` validates a complete template and normalized image, returns N ordered records. All outputs are JSON-serializable native Python values. Recognition is implemented. For compatibility, metadata is optional in standalone tests; when integrating, A must provide both ID and version and verify B succeeded. B process_sheet returns a tuple (aligned, binary), not metadata. Caller selects the matching template; dimensions alone do not prove identity or orientation.

### Strict entry point for A (C05)

```python
from core.integration import recognize_aligned_sheet

rows = recognize_aligned_sheet(
    aligned_image, binary, "binary", template, config["recognition"],
    alignment_ok=alignment_ok,
    template_id=source_template_id,
    template_version=source_template_version,
    preprocessing_config=config["preprocessing"],
)
```

`alignment_ok` must be the boolean True, confirmed by the caller; a failed or unconfirmed alignment raises ALIGNMENT_FAILED. Both source identifiers must be supplied and match the template. The wrapper validates the aligned evidence image, recognition image mode, dimensions, and ROI template. It cannot independently prove orientation, identify the printed template, or match two images to the same submission. B currently returns only `(aligned, binary)`; A/B must establish trusted source metadata and orientation before setting the flag. Do not set it blindly after `process_sheet()`. The old `recognize_answers` signature remains unchanged for standalone work. See `docs/integration.md`.

Example output for one question (synthetic):

```json
{
  "question": 1,
  "answer": "B",
  "status": "VALID",
  "fill_ratios": {"A": 0.03, "B": 0.87, "C": 0.04, "D": 0.05},
  "marked_choices": ["B"],
  "margin": 0.82,
  "needs_review": false
}
```

Examples covering all four statuses (using development defaults):

| question | A | B | C | D | status | answer | marked_choices | margin | needs_review |
|---|---:|---:|---:|---:|---|---|---|---:|---|
| 1 | .03 | .87 | .04 | .05 | VALID | B | [B] | .82 | false |
| 2 | .02 | .03 | .02 | .04 | BLANK | null | [] | .01 | false |
| 3 | .85 | .03 | .81 | .04 | MULTIPLE | null | [A,C] | .04 | false |
| 4 | .03 | .85 | .25 | .04 | UNCERTAIN | null | [B] | .60 | true |

For non-VALID status answer is always None/null. UNCERTAIN recommends optional review; no recognition status blocks grading. A teacher may correct any machine prediction; raw data remains immutable.

## 6. Grading contract (C06)

`grade_answers(recognitions, answer_key, grading_config, *, template) -> dict` (template keyword added to validate expected N independently of key and records). `answer_key`: Python map of integer question numbers 1..N to choices A/B/C/D; accept canonical decimal string keys from JSON (e.g. "1") and integer keys; normalize them to integers and reject collisions, missing, extra or invalid entries. `load_answer_key(path, total_questions)` also rejects duplicate keys in the original JSON before parsing them into a mapping. A Python dictionary cannot recover keys already overwritten before the call. Validate recognition record set and status/answer consistency. Confirm N against template. `grading_config`: grading subsection of omr.json.

VALID correct earns max_score/N and result CORRECT. Every other status/answer receives zero and result WRONG. Manual review is optional and can revise the grade. Equal question weights; no penalties. Output sample (illustrative):

```json
{
  "total_questions": 20,
  "correct": 15,
  "wrong": 5,
  "blank": 1,
  "multiple": 1,
  "uncertain": 1,
  "provisional_score": 7.5,
  "final_score": 7.5,
  "needs_review": true
}
```

correct + wrong = N. blank, multiple and uncertain are diagnostic subsets of wrong; do not add them again. final_score is always numeric and equals provisional_score (retained for compatibility). needs_review flags uncertain questions for optional inspection; it does not block displaying, exporting or saving a grade. A/D must update any old gates based on needs_review. Score uses the full N as denominator, not number of answered questions. Use unrounded values internally; display rounding agreed with A/D. The summary fields are preserved. The implementation also returns `items`, ordered by question number. This additive field is proposed for A/D integration; confirm the detail schema with both members. Each item contains:

```json
{
  "question": 1,
  "answer": "B",
  "correct_answer": "B",
  "status": "VALID",
  "result": "CORRECT",
  "points": 0.5,
  "needs_review": false
}
```

`result` is only CORRECT or WRONG. The four recognition statuses remain unchanged. Points are zero for all WRONG results, and max_score/N for CORRECT. Grading does not mutate recognition records or reclassify fill ratios. The current policy requires blank_score=0, multiple_score=0. review_uncertain=false is the new default; legacy boolean flags (including true) and omission are accepted but do not change the optional-review policy. `max_score` must be positive and finite. Expected question count comes from the validated template, not the key length. The demo key is illustrative only.

## 7. Manual review and visualization (C09–C10)

`apply_corrections` produces effective records separately from raw machine records, with correction question number, effective answer/status, reason and audit metadata supplied by caller. If a teacher chooses to review a question, explicitly resolve it as VALID with a choice or BLANK/MULTIPLE with no choice. Regrade against the same key/version. Never overwrite raw ratios, status or answer. D persists raw and effective values; A shows the current final score and may offer optional review of any status. D versions scores after corrections rather than overwriting history.

C09 review and C10 visualization are implemented; see the signatures and evidence semantics below.


### C09 review API (implemented)

```python
validate_corrections(corrections, total_questions) -> dict
load_corrections(path, total_questions) -> dict
apply_corrections(recognitions, corrections, *, template) -> tuple
review_and_regrade(recognitions, corrections, answer_key, grading_config, *, template) -> dict
crop_question_row(aligned_image, template, question, *, padding=3) -> np.ndarray
```

Correction dictionary accepts integer/canonical string keys; each entry has answer, status, nonblank reason, optional caller-provided reviewer_id and reviewed_at strings. VALID requires A–D; BLANK/MULTIPLE require null. Unresolved questions are omitted. apply_corrections returns effective records and an audit list (original_answer/status plus teacher decision and reason). review_and_regrade returns raw_recognitions, effective_recognitions, corrections, original_grade and grade; the two grade objects retain the C06 schema. Raw data is copied; effective fill_ratios, margin and marked_choices remain machine evidence, while effective answer/status/needs_review reflect human decisions. A/D must use the same key/version and original recognition with current cumulative corrections; D persists review events. The crop uses outer bubble radius plus 3 px default padding on the matching aligned grayscale/BGR image, not binary pixels, for a one-based question number. Caller verifies image/template identity. See docs/manual_review.md for integration and CLI details. INVALID_CORRECTIONS indicates invalid review input.

### C10 visualization API (implemented)

```python
draw_graded_sheet(aligned_image, template, recognitions, grading_result, *, reviewed_questions=(), max_score=10.0) -> np.ndarray
```

Use the matching aligned grayscale/BGR image and original recognition/grade, or the effective recognition/grade from C09. Pass correction question numbers from the C09 audit list to render R. All WRONG questions display a red cross and CORRECT questions a green check. Following the approved visual example, the dashed green key is shown for VALID but incorrect answers only; other wrong statuses get red marks on known strong choices if any. A reviewed MULTIPLE without explicit teacher-selected choices is marked with a cross and R only. The summary always displays final score and two counts. Returns a BGR copy with 190 px of summary appended below the original coordinates (1200 x 1890 for v0.2). Do not feed this output back into recognition. The grade is checked against recognition, key in grading items, and max_score, but submission/key identity must still be verified by A/D. See docs/visualization.md.

## 8. Error handling

Raise `OMRValidationError(ValueError)` with `.code` and a readable message for invalid inputs; A catches it and displays the message. Integration must stop on failed alignment or invalid image/template. No fallback grading on invalid images.

Codes: ALIGNMENT_FAILED, INVALID_IMAGE, INVALID_IMAGE_MODE, INVALID_IMAGE_SIZE, INVALID_TEMPLATE, TEMPLATE_VERSION_MISMATCH, ROI_OUT_OF_BOUNDS, INVALID_CONFIG, INVALID_ANSWER_KEY, INVALID_RECOGNITIONS, INVALID_CORRECTIONS, INVALID_GRADING_RESULT. BLANK/MULTIPLE/UNCERTAIN are recognition outcomes, not exceptions. Unexpected runtime errors are not treated as successful results.

## 9. Acceptance and evidence

C01: agreement on design and input/output examples of the four states; review by A/B/D. C02–C04: overlay all 80 ROIs on real reference, unit tests including boundaries, test blank/dark/light marks. C05: actual B image integration, correct ordering and version/shape checks. C06: known-key hand-calculation tests. C07/C08: compare raw predictions on at least ten labelled sheets (200 answers if all complete), record before/after config. C11: evaluate locked config on separate holdout; record raw accuracy, uncertain rate, false confident predictions, failures and timing. Do not tune on holdout or claim synthetic test performance as real recognition accuracy. C09/C10/C14: verify manual corrections, score, overlay and export end-to-end. C12/C13: report and figures sourced from actual runs. Anonymize data.

## 10. Pending integration confirmations

B: template v0.2 and binary polarity now checked on supplied sample. Orientation and alignment robustness on filled photos remain to be tested. A/D: payload integration, versioning, grade details, review metadata, persistence and score display. Draft values may change in configuration; rerun tests after changes. This document does not certify actual recognition accuracy or completion of the entire C task set.
