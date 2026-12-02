from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path
import sqlite3
from typing import Any, Optional

from database.db import DEFAULT_DB_PATH, get_connection, init_db

VALID_STATUSES = {"VALID", "BLANK", "MULTIPLE", "UNCERTAIN"}
EXPECTED_QUESTIONS = 20


class OMRRepository:
    def __init__(self, db_path: str | Path = DEFAULT_DB_PATH) -> None:
        self.db_path = Path(db_path)
        init_db(self.db_path)

    def save_exam_key(self, exam_code: str, answers: dict[str, str], title: str = "") -> None:
        code = str(exam_code or "").strip()
        if not code:
            raise ValueError("Thiếu exam_code hợp lệ.")
        now = datetime.now().isoformat(timespec="seconds")
        with get_connection(self.db_path) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO exam_keys (exam_code, title, key_version, answers_json, created_at)
                VALUES (?, ?, ?, ?, ?);
                """,
                (code, title, "v1", json.dumps(answers, ensure_ascii=False), now),
            )
            conn.commit()

    def get_by_id(self, submission_id: str) -> Optional[dict[str, Any]]:
        with get_connection(self.db_path) as conn:
            conn.execute("BEGIN")
            row = conn.execute(
                "SELECT * FROM submissions WHERE submission_id = ?;", (submission_id,)
            ).fetchone()
            if not row:
                return None
            ans_rows = conn.execute(
                """
                SELECT question_no, selected_option, status, fill_ratio, is_correct, score_delta
                FROM submission_answers WHERE submission_id = ? ORDER BY question_no ASC;
                """,
                (submission_id,),
            ).fetchall()
            history = []
            for review in conn.execute(
                "SELECT revision, saved_at, previous_score, total_score, corrections_json "
                "FROM submission_reviews WHERE submission_id = ? ORDER BY revision", (submission_id,)
            ):
                entry = dict(review)
                entry["corrections"] = json.loads(entry.pop("corrections_json"))
                history.append(entry)
            return {
                "review_history": history,
                "submission_id": row["submission_id"],
                "exam_code": row["exam_code"],
                "student_code": row["student_code"],
                "source_image": row["source_image"],
                "total_score": row["total_score"],
                "is_reviewed": bool(row["is_reviewed"]),
                "submitted_at": row["submitted_at"],
                "questions": [
                    {
                        "question_no": a["question_no"],
                        "selected_option": a["selected_option"],
                        "status": a["status"],
                        "fill_ratio": a["fill_ratio"],
                        "is_correct": None if a["is_correct"] is None else bool(a["is_correct"]),
                        "score_delta": a["score_delta"],
                    }
                    for a in ans_rows
                ],
            }

    def save_submission(self, data: dict[str, Any]) -> dict[str, Any]:
        sub_id = str(data.get("submission_id", "")).strip()
        exam_code = str(data.get("exam_code", "")).strip()
        questions = data.get("questions") or []

        if not sub_id or not exam_code:
            raise ValueError("Thiếu submission_id hoặc exam_code.")
        if len(questions) != EXPECTED_QUESTIONS:
            raise ValueError(f"Yêu cầu đủ {EXPECTED_QUESTIONS} câu, nhận được {len(questions)} câu.")

        seen_q: set[int] = set()
        answer_rows: list[tuple[Any, ...]] = []
        calc_score = 0.0

        for q in sorted(questions, key=lambda x: int(x["question_no"])):
            q_no = int(q["question_no"])
            status = str(q.get("status", "VALID")).upper()
            if not (1 <= q_no <= EXPECTED_QUESTIONS) or q_no in seen_q:
                raise ValueError(f"Số thứ tự câu không hợp lệ hoặc bị trùng: {q_no}")
            if status not in VALID_STATUSES:
                raise ValueError(f"Trạng thái câu {q_no} không hợp lệ: {status}")

            seen_q.add(q_no)
            is_correct = q.get("is_correct")
            delta = float(q.get("score_delta", 0.5 if (status == "VALID" and is_correct) else 0.0))
            if status == "VALID" and is_correct:
                calc_score += delta

            answer_rows.append(
                (
                    sub_id,
                    q_no,
                    q.get("selected_option"),
                    status,
                    q.get("fill_ratio"),
                    None if is_correct is None else (1 if is_correct else 0),
                    delta,
                )
            )

        final_score = (
            float(data["total_score"])
            if data.get("total_score") is not None
            else round(calc_score, 2)
        )
        submitted_at = data.get("submitted_at") or datetime.now().isoformat(timespec="seconds")

        conn = get_connection(self.db_path)
        try:
            conn.execute("BEGIN IMMEDIATE;")
            conn.execute(
                """
                INSERT INTO submissions (
                    submission_id, exam_code, student_code, source_image,
                    template_version, key_version, total_score, is_reviewed, submitted_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    sub_id,
                    exam_code,
                    data.get("student_code"),
                    data.get("source_image"),
                    data.get("template_version"),
                    data.get("key_version"),
                    final_score,
                    1 if data.get("is_reviewed") else 0,
                    submitted_at,
                ),
            )
            conn.executemany(
                """
                INSERT INTO submission_answers (
                    submission_id, question_no, selected_option, status,
                    fill_ratio, is_correct, score_delta
                ) VALUES (?, ?, ?, ?, ?, ?, ?);
                """,
                answer_rows,
            )
            if "archive_json" in data:
                conn.execute("INSERT INTO submission_evidence VALUES (?, ?)", (sub_id, data["archive_json"]))
            conn.execute("COMMIT;")
        except Exception as exc:
            conn.execute("ROLLBACK;")
            raise RuntimeError(f"Lỗi lưu bài thi (đã rollback): {exc}") from exc
        finally:
            conn.close()

        saved = self.get_by_id(sub_id)
        if saved is None:
            raise RuntimeError("Không thể đọc lại bài thi sau khi lưu.")
        return saved
