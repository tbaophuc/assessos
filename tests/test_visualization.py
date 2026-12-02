import json
from copy import deepcopy
from pathlib import Path

import cv2
import numpy as np
import pytest

from core.answer_detection import classify_answer, recognize_answers
from core.errors import OMRValidationError
from core.grading import grade_answers
from core.input_adapter import prepare_omr_input
from core.review import review_and_regrade
from utils.visualization import COLORS, SUMMARY_HEIGHT, draw_graded_sheet

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def sample():
    template = json.loads((ROOT / 'configs/sheet_template.json').read_text())
    config = json.loads((ROOT / 'configs/omr.json').read_text())
    image = cv2.imread(str(ROOT / 'output_b05/aligned.png'), 0)
    ratios = [(.9, 0, 0, 0), (0, .9, 0, 0), (0, 0, 0, 0),
              (.9, 0, .8, 0), (.9, .2, 0, 0), (0, .2, 0, 0)]
    rows = [classify_answer(i, dict(zip('ABCD', ratios[(i - 1) % 6])),
                            config['recognition']) for i in range(1, 21)]
    key = dict.fromkeys(range(1, 21), 'A')
    grade = grade_answers(rows, key, config['grading'], template=template)
    return image, template, config, rows, key, grade


def has_color(image, color):
    return np.any(np.all(image == color, axis=-1))


def around(image, template, question, choice):
    x, y = template['questions'][question - 1]['choices'][choice]['center_xy']
    return image[y-18:y+19, x-18:x+19]


def test_real_b_blank(sample):
    image, template, config, _, key, _ = sample
    binary = cv2.imread(str(ROOT / 'output_b05/binary.png'), 0)
    binary = prepare_omr_input(binary, 'binary', template)
    rows = recognize_answers(binary, template, config['recognition'])
    grade = grade_answers(rows, key, config['grading'], template=template)
    output = draw_graded_sheet(image, template, rows, grade)
    assert grade['blank'] == 20 and grade['final_score'] == 0
    assert output.shape == (1700 + SUMMARY_HEIGHT, 1200, 3)
    assert output.dtype == np.uint8
    assert not has_color(output[:1700], COLORS['CORRECT'])


@pytest.mark.parametrize('color_image', [False, True])
def test_no_mutation(sample, color_image):
    image, template, _, rows, _, grade = sample
    if color_image:
        image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    before = image.copy()
    data = deepcopy((template, rows, grade))
    output = draw_graded_sheet(image, template, rows, grade)
    assert np.array_equal(image, before)
    assert (template, rows, grade) == data
    assert not np.shares_memory(output, image)
    original = before if color_image else cv2.cvtColor(before, cv2.COLOR_GRAY2BGR)
    assert np.array_equal(output[:1000], original[:1000])


@pytest.mark.parametrize('q,choice,result', [(1, 'A', 'CORRECT'), (2, 'B', 'WRONG'),
                                              (4, 'A', 'WRONG'), (4, 'C', 'WRONG'),
                                              (5, 'A', 'WRONG')])
def test_ring_color(sample, q, choice, result):
    image, template, _, rows, _, grade = sample
    output = draw_graded_sheet(image, template, rows, grade)
    assert has_color(around(output, template, q, choice), COLORS[result])
    x, y = template['questions'][q-1]['choices'][choice]['center_xy']
    assert np.all(output[y, x] == image[y, x])


def test_key_wrong_only(sample):
    image, template, _, rows, _, grade = sample
    output = draw_graded_sheet(image, template, rows, grade)
    assert has_color(around(output, template, 2, 'A'), COLORS['CORRECT'])
    for q in (3, 4, 5, 6):
        assert not has_color(around(output, template, q, 'A'), COLORS['CORRECT'])


@pytest.mark.parametrize('answer,status', [('A', 'VALID'), ('D', 'VALID'), (None, 'BLANK'), (None, 'MULTIPLE')])
def test_reviewed_effective(sample, answer, status):
    image, template, config, rows, key, _ = sample
    review = review_and_regrade(rows, {5: {'answer': answer, 'status': status, 'reason': 'Checked'}},
                                key, config['grading'], template=template)
    output = draw_graded_sheet(image, template, review['effective_recognitions'], review['grade'],
                               reviewed_questions=[5])
    x, y = template['questions'][4]['choices']['D']['center_xy']
    r_area = output[y-10:y+12, x+35:x+50].astype(int)
    assert np.any(r_area[:, :, 0] - r_area[:, :, 2] > 30)
    if status in ('MULTIPLE', 'BLANK'):
        assert not has_color(around(output, template, 5, 'A'), COLORS['WRONG'])
    elif status == 'VALID':
        assert has_color(around(output, template, 5, answer), COLORS['CORRECT' if answer == 'A' else 'WRONG'])


def test_grade_mismatch(sample):
    image, template, _, rows, _, grade = sample
    grade['correct'] += 1
    with pytest.raises(OMRValidationError, match='INVALID_GRADING_RESULT'):
        draw_graded_sheet(image, template, rows, grade)


def test_review_changes_final_summary(sample):
    image, template, config, rows, key, grade = sample
    before = draw_graded_sheet(image, template, rows, grade)
    changes = {r['question']: {'answer': 'A', 'status': 'VALID', 'reason': 'Checked'}
               for r in rows if r['needs_review']}
    review = review_and_regrade(rows, changes, key, config['grading'], template=template)
    after = draw_graded_sheet(image, template, review['effective_recognitions'], review['grade'],
                              reviewed_questions=list(changes))
    assert grade['final_score'] < review['grade']['final_score']
    assert not np.array_equal(before[1700:], after[1700:])


@pytest.mark.parametrize('bad', [None, np.zeros((4, 4), np.uint8), np.zeros((1700, 1200, 4), np.uint8),
                                np.zeros((1700, 1200), np.float32)])
def test_bad_image(sample, bad):
    _, template, _, rows, _, grade = sample
    with pytest.raises(OMRValidationError, match='INVALID_IMAGE'):
        draw_graded_sheet(bad, template, rows, grade)


@pytest.mark.parametrize('bad', [[0], [21], [5], ['1']])
def test_bad_review_number(sample, bad):
    image, template, _, rows, _, grade = sample
    with pytest.raises(OMRValidationError, match='INVALID_CORRECTIONS'):
        draw_graded_sheet(image, template, rows, grade, reviewed_questions=bad)


def test_custom_max_score(sample):
    image, template, config, rows, key, _ = sample
    config['grading']['max_score'] = 100
    grade = grade_answers(rows, key, config['grading'], template=template)
    output = draw_graded_sheet(image, template, rows, grade, max_score=100)
    assert output.shape == (1890, 1200, 3)
    with pytest.raises(OMRValidationError, match='INVALID_GRADING_RESULT'):
        draw_graded_sheet(image, template, rows, grade)


@pytest.mark.parametrize('question', [2, 3, 4, 5, 6])
def test_wrong_symbol_for_every_noncorrect_status(sample, question):
    image, template, _, rows, _, grade = sample
    output = draw_graded_sheet(image, template, rows, grade)
    x, y = template['questions'][question - 1]['choices']['D']['center_xy']
    assert has_color(output[y-8:y+9, x+20:x+34], COLORS['WRONG'])
    assert grade['items'][question-1]['result'] == 'WRONG'
