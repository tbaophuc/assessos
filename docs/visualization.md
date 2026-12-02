# C10 - Visualization

Use `utils.visualization.draw_graded_sheet` after grading or manual review:

```python
from utils.visualization import draw_graded_sheet

image = draw_graded_sheet(aligned, template, results, grade,
                          max_score=config['grading']['max_score'])
# After review:
image = draw_graded_sheet(aligned, template, review['effective_recognitions'],
                          review['grade'],
                          reviewed_questions=[r['question'] for r in review['corrections']],
                          max_score=config['grading']['max_score'])
```

Inputs: aligned uint8 grayscale/BGR from the same submission and template, the effective (or original if never reviewed) recognition list and the corresponding C06 grade. The optional `reviewed_questions` contains the question numbers from C09 audit records, including corrections that confirm an existing answer. Caller's responsibility: match submission/image/template and key version; do not pass a binary image as aligned evidence. The module checks dimensions, template, records and grade consistency using the existing grading function. `INVALID_GRADING_RESULT` indicates inconsistent or malformed grade data. `max_score` must be supplied if different from 10.

Output: a new uint8 BGR image, unchanged sheet coordinates, appended 190-pixel summary. Form20 v0.2 yields 1200 x 1890 (width x height). Streamlit: `st.image(image, channels='BGR')`. It is a display image, not a recognition input. Annotation sizing is tuned for B's 1200 x 1700 layout; recheck spacing if layout changes.

- Green circle and check = correct; red circle and cross = wrong. Dashed green key shown for VALID but incorrect responses, following the approved visual example.
- BLANK, MULTIPLE and UNCERTAIN all display a red cross. Draw red rings only around known machine strong marks for unreviewed multiple/uncertain questions; a weak mark alone gets a cross, without an invented choice.
- After manual review, effective answer/status determine the marks. R is blue and comes from explicit audit numbers. A manually resolved MULTIPLE does not identify particular choices, so only the red cross and R are drawn rather than treating stale machine marks as teacher decisions.
- Final score is always shown. Only Correct and Wrong totals are displayed; diagnostic status counts remain in JSON. Review legend in English using OpenCV built-in font.

## CLI

```powershell
python scripts/demo_omr.py --answer-key configs/answer_key.json --visualize
python scripts/demo_omr.py --answer-key configs/answer_key.json --corrections configs/corrections_demo.json --visualize
python scripts/demo_omr.py output_b05/binary.png --mode binary --aligned-image output_b05/aligned.png --answer-key configs/answer_key.json --visualize
python -m scripts.demo_visualization
python -m pytest tests -q
```

The first three commands write `outputs/graded_images/graded_sheet.png` (replace previous export). The correction file is an artificial test on a blank sheet, not valid exam decisions. The last demo generates `mixed_demo.png` and `mixed_demo_results.json` from artificial black marks drawn on a copy of B's aligned image. Neither demonstrates real filled-sheet accuracy. Do not use demo keys/corrections in production. The CLI does not manage persistent submissions; A/D must handle unique export names and audit persistence.

### Export a reopened SQLite submission

Run from the project root, supplying the matching aligned image and a new PNG path.
The export reads the effective answers, archived key and review history from SQLite.
It checks stored per-question points and total score before drawing the sheet.
Older submissions need their grading evidence imported through the review workflow.

```powershell
python -m scripts.export_saved_sheet outputs/saved_review_demo/example.db DEMO-01 dataset/development/aligned/dev_01.png outputs/saved_review_demo/reviewed-copy.png
```
