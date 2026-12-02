"""Draw grading results on a copy of the aligned sheet."""
import math
from collections.abc import Mapping

import cv2
import numpy as np

from core.answer_detection import CHOICES, validate_template
from core.errors import OMRValidationError
from core.grading import grade_answers, _validate_recognitions
from core.validation import validate_aligned_image

# OpenCV colors are BGR, not RGB.
COLORS = {
    'CORRECT': (60, 133, 22),
    'WRONG': (53, 53, 206),
}
REVIEW_COLOR = (192, 126, 57)
FONT = cv2.FONT_HERSHEY_SIMPLEX
SUMMARY_HEIGHT = 190


def draw_question_result(image, choices, recognition, item, radius, *, reviewed=False):
    """Draw one result in-place on the output canvas, not the source image."""
    result = item['result']
    color = COLORS[result]
    status = item['status']
    if status == 'VALID':
        marked = [item['answer']]
    elif status in ('MULTIPLE', 'UNCERTAIN') and not reviewed:
        marked = recognition.get('marked_choices', [])
    else:
        # A manual MULTIPLE decision does not identify individual marked bubbles.
        marked = []

    for choice in marked:
        center = tuple(choices[choice]['center_xy'])
        cv2.circle(image, center, radius, color, 2, cv2.LINE_AA)

    if result == 'WRONG' and status == 'VALID':
        center = tuple(choices[item['correct_answer']]['center_xy'])
        for start in range(0, 360, 60):
            cv2.ellipse(image, center, (radius, radius), 0, start, start + 35,
                        COLORS['CORRECT'], 2, cv2.LINE_AA)

    x, y = choices['D']['center_xy']
    x += radius + 5
    if result == 'CORRECT':
        cv2.line(image, (x, y), (x + 4, y + 5), color, 2, cv2.LINE_AA)
        cv2.line(image, (x + 4, y + 5), (x + 11, y - 5), color, 2, cv2.LINE_AA)
    else:
        cv2.line(image, (x, y - 5), (x + 10, y + 5), color, 2, cv2.LINE_AA)
        cv2.line(image, (x, y + 5), (x + 10, y - 5), color, 2, cv2.LINE_AA)
    if reviewed:
        cv2.putText(image, 'R', (x + 15, y + 6), FONT, .45, REVIEW_COLOR, 1, cv2.LINE_AA)


def draw_summary(image, grade, max_score, reviewed_count):
    """Append a summary without covering printed content."""
    height, width = image.shape[:2]
    canvas = cv2.copyMakeBorder(image, 0, SUMMARY_HEIGHT, 0, 0,
                                cv2.BORDER_CONSTANT, value=(250, 250, 250))
    cv2.line(canvas, (0, height), (width - 1, height), (190, 190, 190), 1)
    title = f"Final score: {grade['final_score']:.2f}/{max_score:g}"
    cv2.putText(canvas, title, (24, height + 35), FONT, .83, (35, 35, 35), 2, cv2.LINE_AA)
    for i, label in enumerate(('CORRECT', 'WRONG')):
        x = 24 + i * (width - 48) // 2
        cv2.putText(canvas, f'{label.title()}: {grade[label.lower()]}', (x, height + 78),
                    FONT, .75, COLORS[label], 2, cv2.LINE_AA)
    cv2.putText(canvas, 'Dashed green = key for valid but incorrect answers',
                (24, height + 117), FONT, .59, (50, 50, 50), 1, cv2.LINE_AA)
    cv2.putText(canvas, f'R = manually reviewed ({reviewed_count})',
                (24, height + 151), FONT, .65, REVIEW_COLOR, 2, cv2.LINE_AA)
    return canvas


def draw_graded_sheet(aligned_image, template, recognitions, grading_result, *,
                      reviewed_questions=(), max_score=10.0):
    """Return annotated BGR image; inputs remain unchanged."""
    questions = validate_template(template)
    validate_aligned_image(aligned_image, template)
    radius = template['bubble']['outer_radius_px']
    radius = math.ceil(radius) + 1
    records = _validate_recognitions(recognitions, len(questions))
    if not isinstance(reviewed_questions, (list, tuple, set, frozenset)) or any(
            type(n) is not int or n not in questions or records[n]['status'] == 'UNCERTAIN'
            for n in reviewed_questions):
        raise OMRValidationError('INVALID_CORRECTIONS', 'Invalid reviewed question numbers.')
    reviewed = set(reviewed_questions)
    # Confirm that the supplied grade really belongs to these effective records.
    if not isinstance(grading_result, Mapping) or not isinstance(grading_result.get('items'), list):
        raise OMRValidationError('INVALID_GRADING_RESULT', 'Missing grading items.')
    key = {}
    for item in grading_result['items']:
        if (not isinstance(item, Mapping) or type(item.get('question')) is not int
                or item['question'] in key or 'correct_answer' not in item):
            raise OMRValidationError('INVALID_GRADING_RESULT', 'Invalid or duplicate grading item.')
        key[item['question']] = item['correct_answer']
    expected = grade_answers(recognitions, key, {'max_score': max_score, 'blank_score': 0,
                             'multiple_score': 0, 'review_uncertain': False}, template=template)
    if any(grading_result.get(k) != v for k, v in expected.items()):
        raise OMRValidationError('INVALID_GRADING_RESULT', 'Grade does not match recognition or maximum score.')

    canvas = (cv2.cvtColor(aligned_image, cv2.COLOR_GRAY2BGR)
              if aligned_image.ndim == 2 else aligned_image.copy())
    for item in expected['items']:
        number = item['question']
        row = records[number]
        if item['status'] in ('MULTIPLE', 'UNCERTAIN') and number not in reviewed:
            marked = row.get('marked_choices')
            if (not isinstance(marked, list) or any(c not in CHOICES for c in marked)
                    or len(set(marked)) != len(marked)
                    or (item['status'] == 'MULTIPLE' and len(marked) < 2)):
                raise OMRValidationError('INVALID_RECOGNITIONS', 'Invalid machine marked choices.')
        draw_question_result(canvas, questions[number], row, item, radius,
                             reviewed=number in reviewed)
    return draw_summary(canvas, expected, max_score, len(reviewed))
