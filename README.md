# AssessOS

AssessOS is a local-first web application for grading multiple-choice exams from scanned or photographed answer sheets. An instructor can import a class folder, match each sheet to its exam code, grade the batch and open any result alongside the original image.

[Hướng dẫn sử dụng bằng tiếng Việt](README.vi.md) · [Try a sample exam](#try-a-sample-exam) · [Recognition evaluation](reports/c11_holdout/report.md)

![AssessOS dashboard with a synthetic Graphic Design answer sheet, its answer key, grading result and class score distribution](docs/images/assessos-dashboard.png)

## How grading works

1. **Set up an exam.** Choose a 20- or 40-question form, enter an A–D answer key for each exam code, and select a 10- or 100-point scale. Exams with one shared key can use **No exam code**.
2. **Import a class folder.** Review sheet names and codes before grading. Each batch records its answer keys and score scale at creation, so editing the exam later preserves the meaning of earlier grades.
3. **Recognize the marks.** OpenCV locates the sheet corners and aligns the image. The recognition engine measures ink coverage in the four answer regions for each question and distinguishes a single mark, a blank, multiple marks and an uncertain reading.
4. **Review and export.** SQLite stores the original image, annotated result, per-question outcomes and grading time. Instructors can reopen a course in **History**, resume an interrupted batch or export a gradebook as Excel, CSV or a printable PDF.

## Run on Windows

Install **Python 3.11**, **Node.js 22.12 or later** with npm, and Git. In PowerShell:

```powershell
git clone https://github.com/tbaophuc/assessos.git
cd assessos
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r UI/backend/requirements.txt
npm.cmd --prefix UI/frontend ci
.\Start-OMR.cmd
```

Open [AssessOS on localhost](http://127.0.0.1:18608/) and keep the server window open while grading. On subsequent runs, double-click **Start-OMR.cmd**. Grades persist on the host in `outputs/web_submissions/`, which Git excludes. The launcher binds to localhost by default. The application currently has no sign-in or role-based access control.

## Try a sample exam

Open **Scan sheets → Big Data**, select exam code **201** and practice sheet **BD001**, then click **Grade & save**. With the original key, the expected result is **18/20 correct**, or **9/10**. Open **View saved submission** to compare the marked sheet with the original.

For a full class, choose **Batch grading → Graphic Design → Load 40 sample sheets → Grade & save**. This example exercises four answer keys in a single batch. The repository includes **173 synthetic sheets across five courses**. The Machine Learning set also includes deliberately off-center marks for investigating ambiguous results. [Browse sample exams and reference scores](exam_folders/).

## Architecture

| Layer | Implementation | Code |
|---|---|---|
| Instructor workspace | React, TypeScript and Vite. Course setup, scanning, batch grading, history and score distributions. | [Frontend](UI/frontend/src/) |
| Grading API | FastAPI validates image uploads and routes single-sheet and batch requests to the recognition engine. | [API entry point](UI/backend/main.py) |
| Computer vision | Python, OpenCV and NumPy. Perspective correction, template-based bubble detection and answer comparison. | [Recognition and grading](core/) · [Sheet templates](configs/) |
| Persistence | SQLite stores exam revisions, batch snapshots and sheet-level evidence. | [Batch storage](UI/backend/assessments.py) · [Database utilities](database/) |

## Evaluation and limitations

On the recorded **synthetic evaluation** set of 10 sheets (200 questions), the recognition pipeline matched the reference labels on **195/200 questions (97.5%)** with both raw and pre-aligned inputs. This measures question-level recognition on that specific dataset. The same sheets had been processed before the evaluation, so their independence from tuning is unverified. Accuracy on printed exams captured by real cameras still requires separate validation. [Evaluation protocol and results](reports/c11_holdout/report.md).

The last full Python test run recorded **251 passed and one known failure**. In `test_b_pipeline`, the generated binary image differs from the stored pixel reference. To reproduce the suite after installing the application:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest tests UI/backend/tests -q
```

For raw scans, use an upright sheet with all four corners visible. Select **Images already aligned** only for images registered to the matching 1200 × 1700 template. [Algorithm notes](docs/omr_algorithm.md) · [System flowcharts](docs/flowchart_member_c_va_he_thong.md).
