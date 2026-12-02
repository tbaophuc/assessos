import json
from copy import deepcopy
from pathlib import Path

import cv2
import numpy as np
import pytest

from core.answer_detection import classify_answer
from core.errors import OMRValidationError
from core.review import (apply_corrections, crop_question_row, load_corrections,
                         review_and_regrade, validate_corrections)

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def template():
    return json.loads((ROOT / 'configs/sheet_template.json').read_text())


@pytest.fixture
def config():
    return json.loads((ROOT / 'configs/omr.json').read_text())


@pytest.fixture
def rows(config):
    return [classify_answer(i, {'A': .9, 'B': .2 if i in (19, 20) else 0,
                                'C': 0, 'D': 0}, config['recognition'])
            for i in range(1, 21)]


def correction(answer='A', status='VALID', reason='Inspected original mark'):
    return {'answer': answer, 'status': status, 'reason': reason}


def test_regrade(rows, config, template):
    before = deepcopy(rows)
    changes = {19: correction(), '20': correction()}
    result = review_and_regrade(rows, changes, {i: 'A' for i in range(1, 21)},
                                config['grading'], template=template)
    assert result['original_grade']['provisional_score'] == 9
    assert result['original_grade']['final_score'] == 9
    assert result['grade']['correct'] == 20
    assert result['grade']['final_score'] == 10
    assert not result['grade']['needs_review']
    assert result['raw_recognitions'] == before == rows
    assert result['corrections'][0]['original_status'] == 'UNCERTAIN'
    assert result['corrections'][0]['original_answer'] is None
    assert result['corrections'][0]['answer'] == 'A'
    effective = result['effective_recognitions'][18]
    for field in ('fill_ratios', 'margin', 'marked_choices'):
        assert effective[field] == before[18][field]
    effective['fill_ratios']['A'] = 0
    assert rows == before == result['raw_recognitions']
    json.dumps(result, allow_nan=False)


def test_partial_review(rows, config, template):
    result = review_and_regrade(rows, {19: correction()}, {i: 'A' for i in range(1, 21)},
                                config['grading'], template=template)
    assert result['grade']['provisional_score'] == 9.5
    assert result['grade']['uncertain'] == 1
    assert result['grade']['final_score'] == 9.5
    assert result['grade']['needs_review']


@pytest.mark.parametrize('answer,status', [('B', 'VALID'), (None, 'BLANK'), (None, 'MULTIPLE')])
def test_other_review_outcomes(rows, config, template, answer, status):
    result = review_and_regrade(rows, {19: correction(answer, status), 20: correction()},
                                {i: 'A' for i in range(1, 21)}, config['grading'], template=template)
    assert result['grade']['final_score'] == 9.5
    assert result['effective_recognitions'][18]['status'] == status
    assert result['effective_recognitions'][18]['needs_review'] is False


def test_correct_machine_valid(rows, template):
    effective, audit = apply_corrections(rows[::-1], {1: correction('B')}, template=template)
    assert effective[0]['answer'] == 'B' and rows[0]['answer'] == 'A'
    assert audit[0]['original_status'] == 'VALID'
    assert audit[0]['original_answer'] == 'A'
    assert [r['question'] for r in effective] == list(range(1, 21))


def test_empty_changes(rows, template):
    effective, audit = apply_corrections(rows, {}, template=template)
    assert effective == rows and effective is not rows and audit == []
    assert effective[-1]['needs_review']


def test_metadata_and_reason():
    item = dict(correction(reason='  Checked  '), reviewer_id=' teacher1 ', reviewed_at='2026-11-20T09:00:00+07:00')
    cleaned = validate_corrections({'1': item}, 20)
    assert cleaned[1]['reason'] == 'Checked'
    assert cleaned[1]['reviewer_id'] == 'teacher1'
    assert cleaned[1]['reviewed_at'] == item['reviewed_at']
    assert item['reason'] == '  Checked  '


def test_confirm_same_answer(rows, template):
    effective, audit = apply_corrections(rows, {1: correction()}, template=template)
    assert effective == rows and len(audit) == 1


@pytest.mark.parametrize('changes', [
    [], None, {0: correction()}, {21: correction()}, {True: correction()},
    {'01': correction()}, {1: correction(), '1': correction()},
    {1: {}}, {1: correction(reason=' ')}, {1: correction(reason=None)},
    {1: correction('E')}, {1: correction(None)}, {1: correction('A', 'BLANK')},
    {1: correction('A', 'MULTIPLE')}, {1: correction(None, 'UNCERTAIN')},
    {1: dict(correction(), reviewer_id='')}, {1: dict(correction(), reviewed_at=123)},
    {1: dict(correction(), typo=True)},
])
def test_invalid_corrections(changes):
    with pytest.raises(OMRValidationError, match='INVALID_CORRECTIONS'):
        validate_corrections(changes, 20)


def test_invalid_recognition(rows, template):
    with pytest.raises(OMRValidationError, match='INVALID_RECOGNITIONS'):
        apply_corrections(rows[:-1], {}, template=template)


def test_load_json(tmp_path):
    path = tmp_path / 'corrections.json'
    path.write_text(json.dumps({'20': correction()}))
    assert load_corrections(path, 20) == {20: correction()}
    path.write_text('{"20": {}, "20": {}}')
    with pytest.raises(OMRValidationError, match='INVALID_CORRECTIONS'):
        load_corrections(path, 20)


def test_crop_real_image(template):
    aligned = cv2.imread(str(ROOT / 'output_b05/aligned.png'), cv2.IMREAD_GRAYSCALE)
    assert aligned is not None
    crop = crop_question_row(aligned, template, 20)
    assert crop.shape == (37, 145)
    assert np.array_equal(crop, aligned[1417:1454, 633:778])
    assert not np.shares_memory(crop, aligned)
    assert np.min(crop) < np.max(crop)


def test_crop_all_rows(template):
    aligned = cv2.imread(str(ROOT / 'output_b05/aligned.png'), cv2.IMREAD_COLOR)
    for number in range(1, 21):
        crop = crop_question_row(aligned, template, number)
        centers = [b['center_xy'] for b in template['questions'][number - 1]['choices'].values()]
        xs, ys = zip(*centers)
        expected = aligned[min(ys)-18:max(ys)+19, min(xs)-18:max(xs)+19]
        assert np.array_equal(crop, expected)
        assert crop.shape[2] == 3


@pytest.mark.parametrize('image,number,padding,code', [
    (np.zeros((2, 2), np.uint8), 1, 3, 'INVALID_IMAGE_SIZE'),
    (np.zeros((1700, 1200), np.float32), 1, 3, 'INVALID_IMAGE'),
    (np.zeros((1700, 1200, 4), np.uint8), 1, 3, 'INVALID_IMAGE'),
    (np.zeros((1700, 1200), np.uint8), 21, 3, 'INVALID_CORRECTIONS'),
    (np.zeros((1700, 1200), np.uint8), 1, -1, 'INVALID_CONFIG'),
])
def test_bad_crop(template, image, number, padding, code):
    with pytest.raises(OMRValidationError, match=code):
        crop_question_row(image, template, number, padding=padding)


def test_optional_review_can_be_skipped(rows, config, template):
    key = dict.fromkeys(range(1, 21), 'A')
    result = review_and_regrade(rows, {}, key, config['grading'], template=template)
    assert result['original_grade'] == result['grade']
    assert result['grade']['wrong'] == 2
    assert result['grade']['final_score'] == 9
    assert result['grade']['needs_review']
    assert result['corrections'] == []
    assert result['raw_recognitions'] == rows


def test_optional_review_can_lower_score(rows, config, template):
    key = dict.fromkeys(range(1, 21), 'A')
    result = review_and_regrade(rows, {1: correction('B')}, key, config['grading'], template=template)
    assert result['original_grade']['final_score'] == 9
    assert result['grade']['final_score'] == 8.5
    assert result['grade']['wrong'] == 3
    assert result['raw_recognitions'][0]['answer'] == 'A'
