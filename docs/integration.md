# Integration handoff — Member C (v0.4-dev, refactor r1)

## Required input from A/B

The original B pipeline `process_sheet(image)` returns `(aligned, binary)`; it does not return a template ID, version, or orientation verdict. Its binary polarity is ink=0, paper=255. Use the original B template `Form20_EN_6SBD_AD` v0.2. A/B must verify alignment, orientation, template identity and matching submission independently before grading. A matching shape or declared metadata alone does not establish those facts. In particular B's current near-upright corner ordering does not identify a 180-degree upside-down sheet reliably.

```python
from core.integration import recognize_aligned_sheet
from core.grading import grade_answers

# Values below must come from a verified submission, not be hard-coded guesses.
rows = recognize_aligned_sheet(
    aligned, binary, 'binary', template, config['recognition'],
    alignment_ok=alignment_verified,
    template_id=source_template_id,
    template_version=source_template_version,
    preprocessing_config=config['preprocessing'],
)
grade = grade_answers(rows, answer_key, config['grading'], template=template)
```

The new entry point checks the explicit boolean-success flag, exact metadata, both image dimensions/formats and full ROI geometry. It returns the same list of seven-field recognition records as `recognize_answers`. `OMRValidationError.code` includes `ALIGNMENT_FAILED`, `TEMPLATE_VERSION_MISMATCH`, and the existing image and template error codes. Stop on error. A must not grade fallback images. Existing standalone recognition calls remain valid.

## Review and visualization

```python
from core.review import crop_question_row, review_and_regrade
from utils.visualization import draw_graded_sheet

crop = crop_question_row(aligned, template, question=20)
# A displays the crop and raw fill ratios, collects corrections and mandatory reason.
review = review_and_regrade(rows, corrections, answer_key, config['grading'], template=template)
image = draw_graded_sheet(aligned, template, review['effective_recognitions'],
                          review['grade'],
                          reviewed_questions=[c['question'] for c in review['corrections']],
                          max_score=config['grading']['max_score'])
```

Without corrections use raw `rows` and `grade` in `draw_graded_sheet`. Output is BGR (Streamlit: `st.image(image, channels='BGR')`). The demo uses fixed output paths; production A/D must isolate every submission and revision, and not reuse images or output files from a failed run. D stores submission ID, actual template and key versions, policy/config version, immutable raw results, effective results, correction reasons and grade history. A/D must explicitly migrate the meaning of `wrong` and `needs_review` from versions before 0.4:

- `correct + wrong == total_questions`; blank/multiple/uncertain are subsets of wrong.
- `final_score` is numeric immediately; `needs_review` is advisory.
- Each `items[].result` is CORRECT or WRONG. Recognition statuses remain four distinct values.

The strict entry point is implemented and tested against the supplied B sample. It does not certify alignment quality, the identity of files selected by A, or accuracy on real filled exams. No changes to B, web UI, or database.
