"""Compare recognized answers with the answer key."""
import math
from collections.abc import Mapping

from core.answer_detection import CHOICES, validate_template
from core.errors import OMRValidationError
from core.validation import load_unique_json


def validate_answer_key(answer_key, total_questions):
    if type(total_questions) is not int or total_questions <= 0:
        raise OMRValidationError('INVALID_ANSWER_KEY', 'Expected a positive question count.')
    if not isinstance(answer_key, Mapping):
        raise OMRValidationError('INVALID_ANSWER_KEY', 'Expected a dictionary.')

    key = {}
    string_numbers = {str(i) for i in range(1, total_questions + 1)}
    for number, answer in answer_key.items():
        if type(number) is str and number in string_numbers:
            number = int(number)
        if type(number) is not int or not 1 <= number <= total_questions:
            raise OMRValidationError('INVALID_ANSWER_KEY', f'Invalid question: {number!r}.')
        if number in key:
            raise OMRValidationError('INVALID_ANSWER_KEY', f'Duplicate question {number}.')
        if not isinstance(answer, str) or answer not in CHOICES:
            raise OMRValidationError('INVALID_ANSWER_KEY', f'Invalid answer for question {number}.')
        key[number] = answer

    if len(key) != total_questions:
        raise OMRValidationError('INVALID_ANSWER_KEY', 'Missing questions in answer key.')
    return key


def load_answer_key(path, total_questions):
    data = load_unique_json(path, 'INVALID_ANSWER_KEY')
    return validate_answer_key(data, total_questions)


def _validate_grading_config(config):
    if not isinstance(config, Mapping):
        raise OMRValidationError('INVALID_CONFIG', 'Expected a grading configuration.')
    max_score = config.get('max_score')
    if type(max_score) not in (int, float) or not math.isfinite(max_score) or max_score <= 0:
        raise OMRValidationError('INVALID_CONFIG', 'max_score must be a positive finite number.')
    for name in ('blank_score', 'multiple_score'):
        if type(config.get(name)) not in (int, float) or config[name] != 0:
            raise OMRValidationError('INVALID_CONFIG', f'{name} must be zero.')
    # Legacy flag is accepted, but review is optional under the current policy.
    if 'review_uncertain' in config and type(config['review_uncertain']) is not bool:
        raise OMRValidationError('INVALID_CONFIG', 'review_uncertain must be a boolean.')
    return float(max_score)


def _validate_recognitions(recognitions, total):
    if not isinstance(recognitions, list) or len(recognitions) != total:
        raise OMRValidationError('INVALID_RECOGNITIONS', 'Expected one record per question.')
    indexed = {}
    for row in recognitions:
        if not isinstance(row, Mapping):
            raise OMRValidationError('INVALID_RECOGNITIONS', 'Invalid recognition record.')
        number = row.get('question')
        status = row.get('status')
        answer = row.get('answer')
        if type(number) is not int or not 1 <= number <= total or number in indexed:
            raise OMRValidationError('INVALID_RECOGNITIONS', f'Invalid or duplicate question: {number!r}.')
        if not isinstance(status, str) or status not in ('VALID', 'BLANK', 'MULTIPLE', 'UNCERTAIN') or 'answer' not in row:
            raise OMRValidationError('INVALID_RECOGNITIONS', f'Invalid status/answer in question {number}.')
        if (status == 'VALID' and (not isinstance(answer, str) or answer not in CHOICES)) or (status != 'VALID' and answer is not None):
            raise OMRValidationError('INVALID_RECOGNITIONS', f'Answer does not match status in question {number}.')
        if 'needs_review' in row and row['needs_review'] is not (status == 'UNCERTAIN'):
            raise OMRValidationError('INVALID_RECOGNITIONS', f'Invalid review flag in question {number}.')
        indexed[number] = row
    return indexed


def calculate_score(correct, total, max_score=10.0):
    if type(total) is not int or total <= 0 or type(correct) is not int or not 0 <= correct <= total:
        raise OMRValidationError('INVALID_RECOGNITIONS', 'Invalid question counts.')
    if type(max_score) not in (int, float) or not math.isfinite(max_score) or max_score <= 0:
        raise OMRValidationError('INVALID_CONFIG', 'Invalid maximum score.')
    return correct / total * max_score


def grade_answers(recognitions, answer_key, grading_config, *, template):
    total = len(validate_template(template))
    key = validate_answer_key(answer_key, total)
    max_score = _validate_grading_config(grading_config)
    records = _validate_recognitions(recognitions, total)

    counts = dict.fromkeys(('correct', 'wrong', 'blank', 'multiple', 'uncertain'), 0)
    items = []
    for number in range(1, total + 1):
        row = records[number]
        status, answer = row['status'], row['answer']
        result = 'CORRECT' if status == 'VALID' and answer == key[number] else 'WRONG'
        counts[result.lower()] += 1
        if status != 'VALID':
            counts[status.lower()] += 1  # Diagnostic subset of wrong answers.
        points = max_score / total if result == 'CORRECT' else 0.0
        items.append({
            'question': number,
            'answer': answer,
            'correct_answer': key[number],
            'status': status,
            'result': result,
            'points': points,
            'needs_review': status == 'UNCERTAIN',
        })

    score = calculate_score(counts['correct'], total, max_score)
    needs_review = counts['uncertain'] > 0
    return {
        'total_questions': total,
        **counts,
        'provisional_score': score,
        'final_score': score,
        'needs_review': needs_review,
        'items': items,
    }
