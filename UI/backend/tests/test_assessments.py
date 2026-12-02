"""Exercise batch transactions against an isolated SQLite file."""
from io import BytesIO
import json
import sqlite3
from pathlib import Path
from uuid import uuid4

import pytest

pytest.importorskip("fastapi")
from fastapi import HTTPException, UploadFile
from UI.backend.assessments import assessment_routes, BatchInput, ExamInput, PaperInput

LIBRARY = Path(__file__).resolve().parents[3] / "exam_folders"


@pytest.mark.parametrize("size", [20, 40])
@pytest.mark.parametrize("scale", [10, 100])
def test_batch_keeps_key_revision_and_resumes_after_error(tmp_path, size, scale):
    def grade(file, code, keys, confirmed, token, form_size, aligned, preview, max_score):
        if file.file.read() != b"sample-image":
            raise HTTPException(400, "Unreadable sheet")
        assert form_size == size and json.loads(keys) == ["A"] * size
        assert max_score == scale
        return {"exam_code": code, "grade": {"correct": size, "final_score": scale, "max_score": scale, "items": []},
                "annotated_sheet": "preview"}

    def routes():
        router = assessment_routes(tmp_path / "grades.db", LIBRARY, grade)
        return {route.name: route.endpoint for route in router.routes}

    def upload(content):
        return UploadFile(BytesIO(content), filename="student.png")

    api = routes()
    model = ExamInput(course="Statistics", title="Final", size=size, keys={"101":["A"] * size}, max_score=scale)
    exam = api["create_exam"](model)
    batch_id = str(uuid4())
    manifest = BatchInput(id=batch_id, exam_id=exam["id"], revision=1, name="Section A",
                          papers=[PaperInput(path="student.png",code="101",answer_code="101")])
    api["create_batch"](manifest)
    model.revision = 1
    model.keys = {"101":["D"] * size}
    model.max_score = 100 if scale == 10 else 10
    api["edit_exam"](exam["id"], model)
    with pytest.raises(HTTPException) as err:
        api["grade_batch"](batch_id, upload(b"bad-file"), "student.png", True)
    assert err.value.status_code == 400
    assert api["batch"](batch_id)["papers"][0]["status"] == "error"

    reopened = routes()
    reopened["create_batch"](manifest)  # A retry uses the original snapshot.
    for _ in range(2):
        result = reopened["grade_batch"](batch_id, upload(b"sample-image"), "student.png", True)
        assert result["grade"]["final_score"] == scale
    saved = reopened["batch"](batch_id)
    assert saved["exam"]["max_score"] == scale
    assert saved["exam"]["revision"] == 1 and saved["exam"]["keys"]["101"][0] == "A"
    assert len(saved["papers"]) == 1 and saved["papers"][0]["status"] == "graded"
    assert reopened["original"](batch_id,"student.png").body == b"sample-image"
    assert reopened["paper"](batch_id,"student.png")["annotated_sheet"] == "preview"
    with pytest.raises(HTTPException) as conflict:
        reopened["grade_batch"](batch_id,upload(b"different-image"),"student.png",True)
    assert conflict.value.status_code == 409
    assert reopened["batches"](exam["id"])[0]["graded"] == 1


def test_migrate_legacy_catalog_and_batch(tmp_path):
    db_path = tmp_path / "grades.db"
    with sqlite3.connect(db_path) as conn:
        conn.execute("""CREATE TABLE assessments(id TEXT PRIMARY KEY,course TEXT,title TEXT,size INTEGER,
                     keys_json TEXT,revision INTEGER,UNIQUE(course,title))""")
        conn.execute("INSERT INTO assessments VALUES ('old','Physics','Final',20,?,1)",
                     (json.dumps({"A": ["A"] * 20}),))
    api = {route.name: route.endpoint for route in assessment_routes(db_path, LIBRARY, None).routes}
    exam = next(row for row in api["exams"]() if row["id"] == "old")
    assert exam.pop("max_score") == 10
    with sqlite3.connect(db_path) as conn:
        conn.execute("INSERT INTO grading_batches(id,exam_id,name,snapshot,manifest) VALUES ('b','old','Old batch',?,'[]')",
                     (json.dumps(exam),))
        conn.execute("""INSERT INTO batch_papers(batch_id,path,code,answer_code,status,score,grade_json)
                     VALUES ('b','p','A','A','graded',8,'{"final_score":8}')""")
    updated = api["edit_exam"]("old", ExamInput(**exam, max_score=100))
    assert api["batch"]("b")["exam"]["max_score"] == 10
    assert api["paper"]("b","p")["grade"] == {"final_score":8,"max_score":10}
    exam["revision"] = updated["revision"]
    assert api["edit_exam"]("old", ExamInput(**exam))["max_score"] == 100

