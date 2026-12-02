from base64 import b64encode
from io import BytesIO
from typing import Annotated
from contextlib import closing
from hashlib import sha256
from uuid import UUID, uuid4
import json
import os
from pathlib import Path
import sys

import cv2
import numpy as np
from fastapi import FastAPI, Form, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from PIL import Image, UnidentifiedImageError

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from core.grading import grade_answers, validate_answer_key
from core.image_pipeline import process_sheet
from core.integration import recognize_aligned_sheet
from core.db_adapter import save_new_submission
from database.db import get_connection
from database.repository import OMRRepository
from utils.visualization import draw_graded_sheet
from UI.backend.assessments import assessment_routes

WEB_DATA = Path(os.environ.get("OMR_WEB_DATA", ROOT / "outputs" / "web_submissions"))


def web_repository():
    return OMRRepository(WEB_DATA / "submissions.db")

TEMPLATE = json.loads((ROOT / "configs/sheet_template.json").read_text(encoding="utf-8"))
FORM40 = json.loads((ROOT / "configs/sheet_template_40.json").read_text(encoding="utf-8"))
CONFIG = json.loads((ROOT / "configs/omr.json").read_text(encoding="utf-8"))
app = FastAPI(
    title="OMR Assessment Studio API",
    description="Optical mark recognition and exam grading API.",
    version="0.1.0",
)

EXAM_FOLDERS = ROOT / "exam_folders"
for route, folder in [("big-data/phieu", "Big_Data_Form20/phieu"),
                      ("data-science-ai/phieu", "Data_Science_and_Artificial_Intelligence_Form20/phieu"),
                      ("machine-learning/phieu", "Machine_Learning_Form40/phieu"),
                      ("marketing/phieu", "Marketing_Research_Form40/phieu"),
                      ("graphic/phieu", "Graphic_Design_Form40/phieu"),
                      ("graphic/da_cham", "Graphic_Design_Form40/da_cham")]:
    app.mount(f"/api/exam-files/{route}", StaticFiles(directory=EXAM_FOLDERS / folder),
              name=route.replace("/", "-"))

MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_IMAGE_PIXELS = 25_000_000


@app.get("/")
def home():
    if os.environ.get("OMR_SERVE_UI") == "1":
        return FileResponse(ROOT / "UI/frontend/dist/index.html")
    return {"message": "OMR Assessment Studio API is running"}


@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": "omr-backend"}


def read_sheet(file: UploadFile):
    content = file.file.read(MAX_FILE_BYTES + 1)
    if len(content) > MAX_FILE_BYTES:
        raise HTTPException(413, "Image exceeds the 10 MB limit.")

    try:
        with Image.open(BytesIO(content), formats=("JPEG", "PNG")) as image:
            width, height = image.size
            if width * height > MAX_IMAGE_PIXELS:
                raise HTTPException(413, "Image exceeds the 25-megapixel limit.")

            image.load()
            image_format = image.format
    except Image.DecompressionBombError:
        raise HTTPException(413, "Image exceeds the 25-megapixel limit.") from None
    except (UnidentifiedImageError, OSError, ValueError):
        raise HTTPException(400, "Choose a readable JPG or PNG image.") from None

    return content, {
        "filename": file.filename,
        "format": image_format,
        "width": width,
        "height": height,
    }


@app.post("/api/sheets/inspect")
def inspect_sheet(file: UploadFile):
    return read_sheet(file)[1]


@app.post("/api/sheets/grade")
def grade_sheet(file: UploadFile, exam_code: str = Form(...), answers: str = Form(...),
                confirmed_form20: bool = Form(...), save_token: UUID | None = Form(None),
                form_size: int = Form(20), already_aligned: bool = Form(False),
                include_preview: Annotated[bool, Form()] = False,
                max_score: Annotated[int, Form()] = 10):
    if max_score not in (10, 100):
        raise HTTPException(422, "Choose a 10-point or 100-point score scale.")
    if save_token is not None and max_score != 10:
        raise HTTPException(422, "Save 100-point results in a grading batch.")
    if form_size not in (20, 40) or (form_size == 40 and save_token is not None):
        raise HTTPException(422, "This sheet format or save operation is unsupported.")
    template = FORM40 if form_size == 40 else TEMPLATE
    if not confirmed_form20 or not exam_code.strip():
        raise HTTPException(422, "Confirm the sheet format, orientation and exam code.")
    try:
        choices = json.loads(answers)
        if not isinstance(choices, list):
            raise ValueError()
        key = validate_answer_key(dict(enumerate(choices, 1)), template["layout"]["question_count"])
    except ValueError:
        raise HTTPException(422, f"Provide {form_size} answers in question order, using A, B, C or D.") from None
    content, _ = read_sheet(file)
    try:
        gray = cv2.imdecode(np.frombuffer(content, np.uint8), cv2.IMREAD_GRAYSCALE)
        if already_aligned:
            aligned, target, mode = gray, gray, "gray"
        else:
            aligned, target = process_sheet(gray)
            mode = "binary"
        rows = recognize_aligned_sheet(aligned, target, mode, template, CONFIG["recognition"],
                                       alignment_ok=confirmed_form20, template_id=template["template_id"],
                                       template_version=template["version"], preprocessing_config=CONFIG["preprocessing"])
    except (ValueError, cv2.error):
        raise HTTPException(422, f"Could not read the {form_size}-question sheet. Check all four corners and the alignment setting.") from None
    grade = grade_answers(rows, key, {**CONFIG["grading"], "max_score": max_score}, template=template)
    result = {"exam_code": exam_code.strip(), "grade": {**grade, "max_score": max_score}}
    if include_preview:
        marked = draw_graded_sheet(aligned, template, rows, grade,
                                   max_score=max_score)
        ok, jpeg = cv2.imencode(".jpg", marked, [cv2.IMWRITE_JPEG_QUALITY, 88])
        if ok:
            result["annotated_sheet"] = "data:image/jpeg;base64," + b64encode(jpeg).decode("ascii")
    if save_token is None:
        return {**result, "trial_id": str(uuid4())}

    name = (file.filename or "").strip() or "Form20"
    fingerprint = json.dumps([str(save_token), sha256(content).hexdigest(), name, exam_code.strip(), choices])
    submission_id = sha256(fingerprint.encode()).hexdigest()
    repo = web_repository()
    if repo.get_by_id(submission_id) is None:
        metadata = dict(submission_id=submission_id, exam_code=exam_code.strip(), source_image=name,
                        template_id=TEMPLATE["template_id"], template_version=TEMPLATE["version"],
                        key_version=sha256("".join(choices).encode()).hexdigest())
        try:
            save_new_submission(repo, rows, grade, metadata, template=TEMPLATE, config=CONFIG,
                                answer_key=key, alignment_ok=True, archive_dir=WEB_DATA / "archives")
        except (ValueError, RuntimeError):
            if repo.get_by_id(submission_id) is None:
                raise
    return {**result, "submission_id": submission_id}


@app.get("/api/submissions")
def list_submissions():
    with closing(get_connection(web_repository().db_path)) as conn:
        return [dict(row) for row in conn.execute(
            "SELECT submission_id, exam_code, source_image, total_score, submitted_at "
            "FROM submissions ORDER BY submitted_at DESC, rowid DESC")]


@app.get("/api/submissions/{submission_id}")
def get_submission(submission_id: str):
    saved = web_repository().get_by_id(submission_id)
    if saved is None:
        raise HTTPException(404, "Saved submission not found.")
    return saved


app.include_router(assessment_routes(WEB_DATA / "submissions.db", EXAM_FOLDERS, grade_sheet))

if os.environ.get("OMR_SERVE_UI") == "1":
    app.mount("/", StaticFiles(directory=ROOT / "UI/frontend/dist", html=True), name="studio")
