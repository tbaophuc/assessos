"""Persist a new, unreviewed C result using Member D's unchanged repository."""
import json
from contextlib import closing
from copy import deepcopy
from pathlib import Path
from uuid import uuid4

from core.answer_detection import classify_answer
from core.errors import OMRValidationError
from core.grading import grade_answers, validate_answer_key
from core.validation import validate_template_metadata
from core.review import review_and_regrade
from database.db import get_connection


def build_submission(recognitions, grade, metadata, *, template, config,
                     answer_key, alignment_ok):
    """Validate machine evidence and return D's payload plus a full JSON archive.

    alignment_ok is caller-verified; this function cannot detect orientation.
    Reviewed/effective records are not supported by this phase-one API.
    """
    if alignment_ok is not True:
        raise OMRValidationError('ALIGNMENT_FAILED', 'Verified alignment is required before saving.')
    required = ('submission_id', 'exam_code', 'source_image', 'template_id',
                'template_version', 'key_version')
    if not isinstance(metadata, dict) or any(
        not isinstance(metadata.get(k), str) or not metadata[k].strip()
        or metadata[k] != metadata[k].strip() for k in required
    ):
        raise ValueError('Nonblank, trimmed submission and version metadata is required.')
    allowed = set(required) | {'student_code'}
    if metadata.keys() - allowed:
        raise ValueError('Unknown metadata fields; reviewed submissions are not supported.')
    if metadata.get('student_code') is not None and (
        not isinstance(metadata['student_code'], str) or not metadata['student_code'].strip()
    ):
        raise ValueError('student_code must be nonblank text or None.')
    validate_template_metadata(template, metadata['template_id'], metadata['template_version'])
    expected = grade_answers(recognitions, answer_key, config['grading'], template=template)
    if expected['total_questions'] != 20 or config['grading']['max_score'] != 10:
        raise ValueError('D integration requires 20 questions and a 10-point scale.')
    if grade != expected:
        raise ValueError('Grade does not match recognition, answer key and grading policy.')
    rows = sorted(recognitions, key=lambda row: row['question'])
    for row in rows:
        machine = classify_answer(row['question'], row['fill_ratios'], config['recognition'])
        if row != machine:
            raise ValueError('Expected complete raw machine records, not manual corrections.')
    payload = {k: metadata[k] for k in required if k != 'template_id'}
    payload.update(student_code=metadata.get('student_code'),
                   total_score=expected['final_score'], is_reviewed=False,
                   questions=[{
                       'question_no': row['question'], 'selected_option': row['answer'],
                       'status': row['status'], 'fill_ratio': max(row['fill_ratios'].values()),
                       'is_correct': item['result'] == 'CORRECT', 'score_delta': item['points'],
                   } for row, item in zip(rows, expected['items'])])
    archive = deepcopy({
        'archive_version': 1, 'metadata': metadata, 'alignment_ok': True,
        'template': template, 'config': config,
        'answer_key': validate_answer_key(answer_key, 20),
        'raw_recognitions': rows, 'grade': expected, 'database_payload': payload,
        'fill_ratio_policy': 'max', 'review_policy': 'new_unreviewed_submission_only',
    })
    return payload, archive


def save_new_submission(repository, recognitions, grade, metadata, *, template,
                        config, answer_key, alignment_ok, archive_dir):
    """Archive evidence before committing to SQLite; never overwrite a submission.

    On a database failure the archive remains as evidence of the attempted save.
    Its existence alone does not establish a successful database commit.
    """
    payload, archive = build_submission(
        recognitions, grade, metadata, template=template, config=config,
        answer_key=answer_key, alignment_ok=alignment_ok)
    if repository.get_by_id(payload['submission_id']) is not None:
        raise ValueError('submission_id already exists; updates require a separate review API.')
    encoded = json.dumps(archive, ensure_ascii=False, indent=2, allow_nan=False)
    directory = Path(archive_dir)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / (uuid4().hex + '.json')
    with path.open('x', encoding='utf-8') as stream:
        stream.write(encoded)
    try:
        saved = repository.save_submission(dict(payload, archive_json=encoded))
    except Exception as exc:
        raise RuntimeError(f'Database save failed; attempt evidence retained at {path}') from exc
    return {'submission': saved, 'archive_path': str(path.resolve())}

def save_submission_review(repository, submission_id, corrections, *, expected_revision,
                           archive_path=None):
    """Commit a review. Use revision zero for a new review, then len(review_history).

    Older submissions need their original C05 JSON archive on the first review.
    """
    if type(expected_revision) is not int or expected_revision < 0 or not corrections:
        raise ValueError('Supply a nonnegative revision and at least one correction.')
    with closing(get_connection(repository.db_path)) as conn, conn:
        conn.execute('BEGIN IMMEDIATE')
        saved = repository.get_by_id(submission_id)
        if saved is None:
            raise ValueError('Unknown submission.')
        if len(saved['review_history']) != expected_revision:
            raise ValueError('Review revision changed. Reopen the submission.')
        evidence = conn.execute(
            'SELECT archive_json FROM submission_evidence WHERE submission_id=?',
            (submission_id,)).fetchone()
        if evidence is None:
            if archive_path is None or saved['is_reviewed']:
                raise ValueError('Original unreviewed submission and matching archive required.')
            archive = json.loads(Path(archive_path).read_text(encoding='utf-8'))
            payload, _ = build_submission(
                archive['raw_recognitions'], archive['grade'], archive['metadata'],
                template=archive['template'], config=archive['config'],
                answer_key=archive['answer_key'], alignment_ok=archive['alignment_ok'])
            versions = conn.execute(
                'SELECT template_version, key_version FROM submissions WHERE submission_id=?',
                (submission_id,)).fetchone()
            fields = ('submission_id', 'source_image', 'exam_code', 'student_code',
                      'total_score', 'questions')
            if (any(payload[k] != saved[k] for k in fields)
                    or any(payload[k] != versions[k] for k in versions.keys())):
                raise ValueError('Archive does not match this submission.')
            conn.execute('INSERT INTO submission_evidence VALUES (?, ?)',
                         (submission_id, json.dumps(archive, allow_nan=False)))
        else:
            archive = json.loads(evidence['archive_json'])

        current = [{'question': q['question_no'], 'status': q['status'],
                    'answer': q['selected_option']} for q in saved['questions']]
        review = review_and_regrade(current, corrections, archive['answer_key'],
                                    archive['config']['grading'], template=archive['template'])
        grade = review['grade']
        conn.executemany(
            'UPDATE submission_answers SET selected_option=?, status=?, is_correct=?, '
            'score_delta=? WHERE submission_id=? AND question_no=?',
            [(q['answer'], q['status'], q['result'] == 'CORRECT', q['points'],
              submission_id, q['question']) for q in grade['items']])
        conn.execute('UPDATE submissions SET is_reviewed=1, total_score=? WHERE submission_id=?',
                     (grade['final_score'], submission_id))
        conn.execute(
            'INSERT INTO submission_reviews (submission_id, revision, previous_score, '
            'total_score, corrections_json) VALUES (?, ?, ?, ?, ?)',
            (submission_id, expected_revision + 1, saved['total_score'], grade['final_score'],
             json.dumps(review['corrections'], ensure_ascii=False)))
    return repository.get_by_id(submission_id)
