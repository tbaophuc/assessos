"""Export the saved effective grade onto the matching aligned sheet."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3

import cv2

from core.grading import grade_answers
from scripts.demo_omr import read_image
from utils.visualization import draw_graded_sheet


def render_saved_submission(db_path, submission_id, aligned_image):
    uri = Path(db_path).resolve().as_uri() + '?mode=ro'
    with closing(sqlite3.connect(uri, uri=True)) as conn:
        conn.row_factory = sqlite3.Row
        conn.execute('BEGIN')
        saved = conn.execute(
            'SELECT s.total_score, e.archive_json FROM submissions s LEFT JOIN '
            'submission_evidence e USING (submission_id) WHERE s.submission_id=?',
            (submission_id,)).fetchone()
        if saved is None or saved['archive_json'] is None:
            raise ValueError('Submission or its archived grading evidence is missing.')
        archive = json.loads(saved['archive_json'])
        answers = conn.execute(
            'SELECT question_no, selected_option, status, score_delta, is_correct '
            'FROM submission_answers WHERE submission_id=? ORDER BY question_no',
            (submission_id,)).fetchall()
        reviews = conn.execute(
            'SELECT corrections_json FROM submission_reviews WHERE submission_id=? '
            'ORDER BY revision', (submission_id,)).fetchall()

    records = archive['raw_recognitions']
    if [r['question'] for r in records] != [r['question_no'] for r in answers]:
        raise ValueError('Archived and stored question numbers differ.')
    for record, answer in zip(records, answers):
        record.update(answer=answer['selected_option'], status=answer['status'],
                      needs_review=answer['status'] == 'UNCERTAIN')
    config = archive['config']['grading']
    template = archive['template']
    grade = grade_answers(records, archive['answer_key'], config, template=template)
    if grade['final_score'] != saved['total_score'] or any(
        item['points'] != answer['score_delta'] or
        (item['result'] == 'CORRECT') != answer['is_correct']
        for item, answer in zip(grade['items'], answers)
    ):
        raise ValueError('Stored scores differ from the saved answers and answer key.')
    reviewed = {item['question'] for review in reviews
                for item in json.loads(review['corrections_json'])}
    image = draw_graded_sheet(aligned_image, template, records, grade,
                              reviewed_questions=reviewed, max_score=config['max_score'])
    return image, grade, len(reviews)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('database', type=Path)
    parser.add_argument('submission_id')
    parser.add_argument('aligned_image', type=Path, help='Aligned image from this submission')
    parser.add_argument('output', type=Path, help='New PNG file')
    args = parser.parse_args()
    if args.output.suffix.lower() != '.png':
        parser.error('Output must be a PNG file.')
    image, grade, revision = render_saved_submission(
        args.database, args.submission_id, read_image(args.aligned_image))
    ok, png = cv2.imencode('.png', image)
    if not ok:
        raise RuntimeError('PNG encoding failed.')
    with args.output.open('xb') as stream:
        stream.write(png.tobytes())
    print(f"{args.submission_id} | revision {revision} | score {grade['final_score']} | {args.output}")


if __name__ == '__main__':
    main()
