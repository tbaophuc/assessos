"""Persistent exam catalog and grading batches for the web workspace."""
import json
from contextlib import closing, contextmanager
from hashlib import sha256
from uuid import UUID, uuid4
from sqlite3 import IntegrityError
from typing import Literal

from fastapi import APIRouter, Form, HTTPException, Response, UploadFile
from pydantic import BaseModel, Field

from database.db import get_connection

SAMPLES = {
    "data-science-ai": ("Data Science and Artificial Intelligence", "Data_Science_and_Artificial_Intelligence_Form20", 20),
    "graphic": ("Graphic Design", "Graphic_Design_Form40", 40),
    "marketing": ("Marketing Research", "Marketing_Research_Form40", 40),
    "big-data": ("Big Data", "Big_Data_Form20", 20),
    "machine-learning": ("Machine Learning", "Machine_Learning_Form40", 40),
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS assessments (
 id TEXT PRIMARY KEY, course TEXT NOT NULL COLLATE NOCASE, title TEXT NOT NULL COLLATE NOCASE,
 size INTEGER NOT NULL CHECK(size IN (20,40)), keys_json TEXT NOT NULL, revision INTEGER NOT NULL,
 max_score INTEGER NOT NULL DEFAULT 10 CHECK(max_score IN (10,100)),
 UNIQUE(course,title)
);
CREATE TABLE IF NOT EXISTS grading_batches (
 id TEXT PRIMARY KEY, exam_id TEXT NOT NULL REFERENCES assessments(id), name TEXT NOT NULL,
 snapshot TEXT NOT NULL, manifest TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS batches_by_exam ON grading_batches(exam_id,created_at);
CREATE TABLE IF NOT EXISTS batch_papers (
 batch_id TEXT NOT NULL REFERENCES grading_batches(id), path TEXT NOT NULL, code TEXT NOT NULL,
 answer_code TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending', error TEXT, score REAL,
 correct INTEGER, grade_json TEXT, preview TEXT, digest TEXT, graded_at TEXT,
 PRIMARY KEY(batch_id,path)
);
CREATE TABLE IF NOT EXISTS batch_originals (
 batch_id TEXT NOT NULL, path TEXT NOT NULL, image BLOB NOT NULL, aligned INTEGER NOT NULL,
 PRIMARY KEY(batch_id,path), FOREIGN KEY(batch_id,path) REFERENCES batch_papers(batch_id,path)
);
"""


class ExamInput(BaseModel):
    course: str = Field(min_length=1, max_length=120)
    title: str = Field(min_length=1, max_length=160)
    size: Literal[20, 40]
    max_score: Literal[10, 100] = 10
    keys: dict[str, list[str]]
    revision: int = 0


class TrashSelection(BaseModel):
    ids: list[str] = Field(min_length=1)
    trashed: bool


class PaperInput(BaseModel):
    path: str = Field(min_length=1, max_length=1024)
    code: str
    answer_code: str


class BatchInput(BaseModel):
    id: UUID
    exam_id: str
    revision: int
    name: str = Field(min_length=1, max_length=160)
    papers: list[PaperInput] = Field(min_length=1)


def exam_record(row):
    return dict(id=row["id"], course=row["course"], title=row["title"], size=row["size"],
                keys=json.loads(row["keys_json"]), revision=row["revision"], max_score=row["max_score"])


def snapshot_exam(snapshot):
    exam = json.loads(snapshot)
    exam.setdefault("max_score", 10)
    return exam


def assessment_routes(db_path, library, grade_sheet):
    router = APIRouter(prefix="/api")

    @contextmanager
    def connection():
        with closing(get_connection(db_path)) as db, db:
            yield db

    with connection() as db:
        db.executescript(SCHEMA)
        db.execute("BEGIN IMMEDIATE")
        if "max_score" not in {col["name"] for col in db.execute("PRAGMA table_info(assessments)")}:
            db.execute("ALTER TABLE assessments ADD COLUMN max_score INTEGER NOT NULL DEFAULT 10 CHECK(max_score IN (10,100))")
        if "trashed_at" not in {col["name"] for col in db.execute("PRAGMA table_info(grading_batches)")}:
            db.execute("ALTER TABLE grading_batches ADD COLUMN trashed_at TEXT")
        for ident, (course, folder, size) in SAMPLES.items():
            keys = json.loads((library / folder / "dataset.json").read_text(encoding="utf-8-sig"))["keys"]
            db.execute("INSERT OR IGNORE INTO assessments(id,course,title,size,keys_json,revision) VALUES (?,?,?,?,?,1)",
                       (ident, course, "Practice exam", size, json.dumps(keys)))

    @router.get("/exams")
    def exams():
        with connection() as db:
            return [exam_record(row) for row in db.execute("SELECT * FROM assessments ORDER BY course,title")]

    def save_exam(body, ident=None):
        name, title = body.course.strip(), body.title.strip()
        if not name or not title or not body.keys:
            raise HTTPException(422, "Enter a course, an exam title and a complete answer key.")
        for code, answers in body.keys.items():
            if not code.strip() or code != code.strip() or len(code)>80 or len(answers)!=body.size or any(a not in ("A","B","C","D") for a in answers):
                raise HTTPException(422, f"Each exam code needs {body.size} answers from A to D.")
        with connection() as db:
            try:
                existing_course = db.execute("SELECT course FROM assessments WHERE course=? LIMIT 1", (name,)).fetchone()
                if existing_course:
                    name = existing_course["course"]
                if ident is None:
                    ident = str(uuid4())
                    db.execute("""INSERT INTO assessments(id,course,title,size,keys_json,revision,max_score)
                                VALUES (?,?,?,?,?,1,?)""", (ident,name,title,body.size,json.dumps(body.keys),body.max_score))
                else:
                    scale = body.max_score if "max_score" in body.model_fields_set else None
                    result = db.execute("""UPDATE assessments SET course=?,title=?,size=?,keys_json=?,
                        max_score=COALESCE(?,max_score),revision=revision+1 WHERE id=? AND revision=?""",
                        (name,title,body.size,json.dumps(body.keys),scale,ident,body.revision))
                    if not result.rowcount:
                        raise HTTPException(409, "The exam changed. Reload its keys before saving.")
            except IntegrityError:
                raise HTTPException(409, "This course already has an exam with that title.") from None
            return exam_record(db.execute("SELECT * FROM assessments WHERE id=?", (ident,)).fetchone())

    @router.post("/exams")
    def create_exam(body: ExamInput):
        return save_exam(body)

    @router.put("/exams/{ident}")
    def edit_exam(ident: str, body: ExamInput):
        return save_exam(body, ident)

    @router.post("/batches")
    def create_batch(body: BatchInput):
        ident = str(body.id)
        manifest = json.dumps([p.model_dump() for p in body.papers], sort_keys=True)
        with connection() as db:
            db.execute("BEGIN IMMEDIATE")
            old = db.execute("SELECT * FROM grading_batches WHERE id=?", (ident,)).fetchone()
            if old:
                if (old["exam_id"],old["manifest"],old["name"]) != (body.exam_id,manifest,body.name.strip()):
                    raise HTTPException(409, "Batch ID already belongs to another selection.")
                return {"id": ident}
            row = db.execute("SELECT * FROM assessments WHERE id=?", (body.exam_id,)).fetchone()
            if not row or row["revision"] != body.revision:
                raise HTTPException(409, "Reload the current exam and its answer keys before grading.")
            exam = exam_record(row)
            if not body.name.strip() or len({p.path for p in body.papers}) != len(body.papers):
                raise HTTPException(422, "Enter a batch name and use unique sheet paths.")
            for p in body.papers:
                if p.answer_code not in exam["keys"] or p.code not in (p.answer_code, "No exam code"):
                    raise HTTPException(422, "Confirm an answer key for every selected sheet.")
            db.execute("INSERT INTO grading_batches(id,exam_id,name,snapshot,manifest) VALUES(?,?,?,?,?)",
                       (ident,body.exam_id,body.name.strip(),json.dumps(exam),manifest))
            db.executemany("INSERT INTO batch_papers(batch_id,path,code,answer_code) VALUES(?,?,?,?)",
                           [(ident,p.path,p.code,p.answer_code) for p in body.papers])
        return {"id":ident}

    @router.get("/history/folders")
    def history_folders(course: str = "", trashed: bool = False):
        with connection() as db:
            return [dict(r) for r in db.execute("""
                SELECT b.id,b.name,json_extract(b.snapshot,'$.course') AS course,b.created_at,
                       b.trashed_at,count(*) AS papers
                FROM grading_batches b JOIN batch_papers p ON p.batch_id=b.id
                WHERE (b.trashed_at IS NOT NULL)=? AND (?='' OR json_extract(b.snapshot,'$.course')=? COLLATE NOCASE)
                GROUP BY b.id ORDER BY COALESCE(b.trashed_at,b.created_at) DESC,b.rowid DESC""",
                (trashed,course,course))]

    @router.post("/history/trash")
    def change_trash(body: TrashSelection):
        ids = set(body.ids)
        with connection() as db:
            db.execute("BEGIN IMMEDIATE")
            for ident in ids:
                cur = db.execute("""UPDATE grading_batches SET trashed_at=CASE WHEN ?
                    THEN COALESCE(trashed_at,CURRENT_TIMESTAMP) ELSE NULL END WHERE id=?""",(body.trashed,ident))
                if not cur.rowcount:
                    raise HTTPException(404, "Batch not found.")
        return {"updated":len(ids)}

    @router.get("/history/courses")
    def history_courses():
        with connection() as db:
            return [dict(r) for r in db.execute("""
                SELECT json_extract(b.snapshot,'$.course') AS course, COUNT(*) AS papers,
                       COUNT(DISTINCT b.id) AS batches, MAX(p.graded_at) AS latest
                FROM grading_batches b JOIN batch_papers p ON p.batch_id=b.id
                WHERE b.trashed_at IS NULL AND p.status='graded' GROUP BY course COLLATE NOCASE
                ORDER BY latest DESC, course COLLATE NOCASE""")]

    @router.get("/history/papers")
    def history_papers(course: str):
        with connection() as db:
            return [dict(r) for r in db.execute("""
                SELECT b.id AS batch_id,b.exam_id,b.name AS batch,p.path,p.code,p.correct,p.score,p.graded_at,
                       json_extract(b.snapshot,'$.size') AS size,
                       COALESCE(json_extract(b.snapshot,'$.max_score'),10) AS max_score
                FROM grading_batches b JOIN batch_papers p ON p.batch_id=b.id
                WHERE json_extract(b.snapshot,'$.course')=? COLLATE NOCASE AND b.trashed_at IS NULL AND p.status='graded'
                ORDER BY p.graded_at DESC,p.rowid DESC""",(course,))]

    @router.get("/batches")
    def batches(exam_id: str):
        with connection() as db:
            return [dict(r) for r in db.execute("""
                WITH summary AS (
                    SELECT b.id,b.rowid AS sequence,b.name,b.snapshot,b.created_at,COUNT(*) AS total,
                           SUM(p.status='graded') AS graded,SUM(p.status='error') AS errors,AVG(p.score) AS average
                    FROM grading_batches b JOIN batch_papers p ON b.id=p.batch_id WHERE b.exam_id=? AND b.trashed_at IS NULL
                    GROUP BY b.id
                )
                SELECT s.id,s.name,s.created_at,s.total,s.graded,s.errors,s.average,
                    (s.total=1 AND s.graded=1 AND EXISTS (
                        SELECT 1 FROM summary newer
                        JOIN batch_papers n ON n.batch_id=newer.id
                        JOIN batch_papers old ON old.batch_id=s.id AND old.digest=n.digest
                        WHERE newer.sequence>s.sequence AND newer.total>1 AND newer.graded=newer.total
                          AND newer.snapshot=s.snapshot AND old.code=n.code AND old.answer_code=n.answer_code
                          AND old.score=n.score AND (old.path=n.path OR substr(n.path,-length(old.path)-1)='/'||old.path)
                    )) AS included_in_batch
                FROM summary s ORDER BY s.created_at DESC,s.sequence DESC""", (exam_id,))]

    @router.get("/batches/{ident}")
    def batch(ident: str):
        with connection() as db:
            b = db.execute("SELECT * FROM grading_batches WHERE id=? AND trashed_at IS NULL", (ident,)).fetchone()
            if not b:
                raise HTTPException(404, "Batch not found.")
            papers = db.execute("""SELECT path,code,answer_code,status,error,score,correct,graded_at
                FROM batch_papers WHERE batch_id=? ORDER BY rowid""", (ident,))
            return dict(id=ident,name=b["name"],exam=snapshot_exam(b["snapshot"]),papers=[dict(p) for p in papers])

    def saved_result(row):
        grade = json.loads(row["grade_json"])
        grade.setdefault("max_score", 10)
        return dict(exam_code=row["code"], grade=grade, annotated_sheet=row["preview"])

    @router.get("/batches/{ident}/paper")
    def paper(ident: str, path: str):
        with connection() as db:
            row = db.execute("SELECT * FROM batch_papers WHERE batch_id=? AND path=? AND status='graded'",
                             (ident,path)).fetchone()
            if not row:
                raise HTTPException(404, "Saved sheet not found.")
            return saved_result(row)

    @router.post("/batches/{ident}/grade")
    def grade_batch(ident: str, file: UploadFile, path: str = Form(...), already_aligned: bool = Form(False)):
        with connection() as db:
            row = db.execute("""SELECT p.*,b.snapshot FROM batch_papers p JOIN grading_batches b ON b.id=p.batch_id
                WHERE p.batch_id=? AND p.path=? AND b.trashed_at IS NULL""", (ident,path)).fetchone()
            if not row:
                raise HTTPException(404, "Sheet is not in this batch.")
        exam = snapshot_exam(row["snapshot"])
        def fingerprint():
            file.file.seek(0)
            return sha256(file.file.read(10*1024*1024+1)).hexdigest()
        if row["status"] == "graded":
            if row["digest"] != fingerprint():
                raise HTTPException(409, "A different image already occupies this sheet in the batch.")
            return saved_result(row)
        try:
            result = grade_sheet(file,row["code"],json.dumps(exam["keys"][row["answer_code"]]),
                                 True,None,exam["size"],already_aligned,True,max_score=exam["max_score"])
        except HTTPException as exc:
            with connection() as db:
                db.execute("UPDATE batch_papers SET status='error',error=? WHERE batch_id=? AND path=? AND status!='graded'",
                           (str(exc.detail),ident,path))
            raise
        grade = result["grade"]
        file.file.seek(0)
        source = file.file.read()
        digest = sha256(source).hexdigest()
        with connection() as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT trashed_at FROM grading_batches WHERE id=?", (ident,)).fetchone()["trashed_at"] is not None:
                raise HTTPException(409, "Restore this batch before grading.")
            cursor = db.execute("""UPDATE batch_papers SET status='graded',error=NULL,score=?,correct=?,
                grade_json=?,preview=?,digest=?,graded_at=CURRENT_TIMESTAMP WHERE batch_id=? AND path=? AND status!='graded'""",
                (grade["final_score"],grade["correct"],json.dumps(grade),result.get("annotated_sheet"),digest,ident,path))
            if not cursor.rowcount:
                stored = db.execute("SELECT * FROM batch_papers WHERE batch_id=? AND path=?", (ident,path)).fetchone()
                if stored["digest"] != digest:
                    raise HTTPException(409, "A different image already occupies this sheet.")
                return saved_result(stored)
            db.execute("INSERT INTO batch_originals VALUES(?,?,?,?)", (ident,path,source,int(already_aligned)))
        return result

    @router.get("/batches/{ident}/original")
    def original(ident: str, path: str):
        with connection() as db:
            row = db.execute("SELECT image FROM batch_originals WHERE batch_id=? AND path=?", (ident,path)).fetchone()
        if not row:
            raise HTTPException(404, "Original sheet not found.")
        image = row["image"]
        return Response(image, media_type="image/png" if image.startswith(b"\x89PNG") else "image/jpeg")

    return router
