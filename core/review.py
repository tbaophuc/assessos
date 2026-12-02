"""Manual corrections and review crops from the aligned sheet."""
import math
from collections.abc import Mapping
from copy import deepcopy

from core.answer_detection import CHOICES, validate_template
from core.errors import OMRValidationError
from core.validation import load_unique_json
from core.grading import _validate_recognitions, grade_answers
from core.validation import validate_aligned_image


def validate_corrections(corrections, total_questions):
    if type(total_questions) is not int or total_questions < 1:
        raise OMRValidationError('INVALID_CORRECTIONS', 'Invalid question count.')
    if not isinstance(corrections, Mapping):
        raise OMRValidationError('INVALID_CORRECTIONS', 'Expected a dictionary.')

    cleaned = {}
    numbers = {str(i): i for i in range(1, total_questions + 1)}
    for number, change in corrections.items():
        if type(number) is str:
            number = numbers.get(number)
        if type(number) is not int or not 1 <= number <= total_questions or number in cleaned:
            raise OMRValidationError('INVALID_CORRECTIONS', f'Invalid or duplicate question: {number}.')
        if not isinstance(change, Mapping) or not {'answer', 'status', 'reason'} <= change.keys():
            raise OMRValidationError('INVALID_CORRECTIONS', f'Missing correction fields for question {number}.')
        if change.keys() - {'answer', 'status', 'reason', 'reviewer_id', 'reviewed_at'}:
            raise OMRValidationError('INVALID_CORRECTIONS', f'Unknown correction fields for question {number}.')

        answer, status, reason = change['answer'], change['status'], change['reason']
        if status not in ('VALID', 'BLANK', 'MULTIPLE'):
            raise OMRValidationError('INVALID_CORRECTIONS', f'Invalid review status for question {number}.')
        if (status == 'VALID' and (not isinstance(answer, str) or answer not in CHOICES)) or (status != 'VALID' and answer is not None):
            raise OMRValidationError('INVALID_CORRECTIONS', f'Answer does not match status in question {number}.')
        if not isinstance(reason, str) or not reason.strip():
            raise OMRValidationError('INVALID_CORRECTIONS', f'Reason required for question {number}.')

        item = {'answer': answer, 'status': status, 'reason': reason.strip()}
        for field in ('reviewer_id', 'reviewed_at'):
            if field in change:
                value = change[field]
                if not isinstance(value, str) or not value.strip():
                    raise OMRValidationError('INVALID_CORRECTIONS', f'Invalid {field} for question {number}.')
                item[field] = value.strip()
        cleaned[number] = item
    return cleaned


def load_corrections(path, total_questions):
    data = load_unique_json(path, 'INVALID_CORRECTIONS')
    return validate_corrections(data, total_questions)


def apply_corrections(recognitions, corrections, *, template):
    total = len(validate_template(template))
    records = _validate_recognitions(recognitions, total)
    changes = validate_corrections(corrections, total)
    effective = [deepcopy(records[number]) for number in range(1, total + 1)]
    audit = []
    for number, change in sorted(changes.items()):
        row = effective[number - 1]
        audit.append({
            'question': number,
            'original_answer': row['answer'],
            'original_status': row['status'],
            **change,
        })
        # Fill ratios, margin and marked choices still describe the machine reading.
        row.update(answer=change['answer'], status=change['status'], needs_review=False)
    return effective, audit


def review_and_regrade(recognitions, corrections, answer_key, grading_config, *, template):
    original_grade = grade_answers(recognitions, answer_key, grading_config, template=template)
    effective, audit = apply_corrections(recognitions, corrections, template=template)
    grade = grade_answers(effective, answer_key, grading_config, template=template)
    return {
        'raw_recognitions': deepcopy(sorted(recognitions, key=lambda row: row['question'])),
        'effective_recognitions': effective,
        'corrections': audit,
        'original_grade': original_grade,
        'grade': grade,
    }


def crop_question_row(aligned_image, template, question, *, padding=3):
    """Return a copy of the four complete bubbles and surrounding pixels."""
    questions = validate_template(template)
    if type(question) is not int or question not in questions:
        raise OMRValidationError('INVALID_CORRECTIONS', 'Question number out of range.')
    if type(padding) is not int or padding < 0:
        raise OMRValidationError('INVALID_CONFIG', 'Padding must be a nonnegative integer.')
    height, width = validate_aligned_image(aligned_image, template)
    radius = template['bubble']['outer_radius_px']
    extent = max(math.ceil(radius), template['bubble']['roi_side_px'] // 2) + padding
    xs, ys = zip(*(questions[question][choice]['center_xy'] for choice in CHOICES))
    x1, x2 = max(0, min(xs) - extent), min(width, max(xs) + extent + 1)
    y1, y2 = max(0, min(ys) - extent), min(height, max(ys) + extent + 1)
    return aligned_image[y1:y2, x1:x2].copy()
