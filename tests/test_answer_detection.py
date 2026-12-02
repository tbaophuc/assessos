import copy
import json
from pathlib import Path

import cv2
import numpy as np
import pytest

from core.answer_detection import (
    answer_centers, extract_roi, fill_fraction, recognize_answers, validate_template,
)
from core.errors import OMRValidationError
from core.image_pipeline import process_sheet
from core.input_adapter import prepare_omr_input

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def template():
    return json.loads((ROOT / 'configs/sheet_template.json').read_text(encoding='utf-8'))


@pytest.fixture
def config():
    return json.loads((ROOT / 'configs/omr.json').read_text(encoding='utf-8'))['recognition']


@pytest.fixture
def b_binary():
    image = cv2.imread(str(ROOT / 'output_b05/binary.png'), cv2.IMREAD_GRAYSCALE)
    assert image is not None
    return image


def test_b_template(template):
    questions = validate_template(template)
    assert len(questions) == 20
    assert sum(len(q) for q in questions.values()) == 80
    assert answer_centers(template, 0)['A']['roi_xywh'] == [422, 1050, 17, 17]
    assert answer_centers(template, 19)['D']['roi_xywh'] == [751, 1427, 17, 17]


def test_binary_normal(template, b_binary):
    before = b_binary.copy()
    inverted = prepare_omr_input(b_binary, 'binary', template)
    assert np.array_equal(inverted, 255 - before)
    assert np.array_equal(b_binary, before)
    assert not np.shares_memory(b_binary, inverted)


def test_binary_normal_rejects_gray(template, b_binary):
    b_binary[0, 0] = 128
    with pytest.raises(OMRValidationError, match='INVALID_IMAGE'):
        prepare_omr_input(b_binary, 'binary', template)


@pytest.mark.parametrize('mode', ['gray', 'bgr', 'binary_inv'])
def test_adapter_b_schema(template, b_binary, mode):
    if mode == 'bgr':
        image = cv2.cvtColor(b_binary, cv2.COLOR_GRAY2BGR)
    elif mode == 'binary_inv':
        image = 255 - b_binary
    else:
        image = b_binary
    assert np.array_equal(prepare_omr_input(image, mode, template), 255-b_binary)


@pytest.mark.parametrize('pixels', [0, 29, 72, 87, 289])
def test_fill_fraction(pixels):
    roi = np.zeros((17, 17), dtype=np.uint8)
    roi.flat[:pixels] = 255
    assert fill_fraction(roi) == pytest.approx(pixels / 289)


@pytest.mark.parametrize('roi', [np.zeros((0, 17), np.uint8), np.full((17,17), 128, np.uint8), np.zeros((17,17), np.float32)])
def test_bad_fill_fraction(roi):
    with pytest.raises(OMRValidationError, match='INVALID_IMAGE'):
        fill_fraction(roi)


def test_extract_exact_coordinates(b_binary):
    crop = extract_roi(b_binary, [422, 1050, 17, 17])
    assert crop.shape == (17, 17)
    assert np.array_equal(crop, b_binary[1050:1067, 422:439])


@pytest.mark.parametrize('change,code', [
    ('missing', 'INVALID_TEMPLATE'), ('duplicate', 'INVALID_TEMPLATE'),
    ('choice', 'INVALID_TEMPLATE'), ('overlap', 'INVALID_TEMPLATE'),
    ('bounds', 'ROI_OUT_OF_BOUNDS'), ('size', 'INVALID_TEMPLATE'),
    ('center', 'INVALID_TEMPLATE'), ('non_integer', 'INVALID_TEMPLATE'),
])
def test_invalid_template(template, change, code):
    q = template['questions']
    a = q[0]['choices']['A']
    if change == 'missing': q.pop()
    elif change == 'duplicate': q[1]['number'] = q[0]['number']
    elif change == 'choice': q[0]['choices'].pop('D')
    elif change == 'overlap': q[0]['choices']['B'] = copy.deepcopy(a)
    elif change == 'bounds': a['roi_xywh'][0] = -1
    elif change == 'size': a['roi_xywh'][2] = 16
    elif change == 'center': a['center_xy'][0] += 1
    elif change == 'non_integer': a['roi_xywh'][0] = 422.0
    with pytest.raises(OMRValidationError) as exc:
        validate_template(template)
    assert exc.value.code == code


def test_blank_b_sheet(template, config, b_binary):
    inverted = prepare_omr_input(b_binary, 'binary', template)
    results = recognize_answers(inverted, template, config)
    assert [r['question'] for r in results] == list(range(1, 21))
    assert all(r['status'] == 'BLANK' and r['answer'] is None for r in results)
    assert all(list(r['fill_ratios'].values()) == [0.0]*4 for r in results)
    json.dumps(results, allow_nan=False)


def test_b_pipeline(template, config, b_binary):
    raw = cv2.imread(str(ROOT / 'samples/phieu_nghieng.png'), cv2.IMREAD_GRAYSCALE)
    aligned, binary = process_sheet(raw)
    assert aligned.shape == (1700, 1200)
    assert np.array_equal(binary, b_binary)
    result = recognize_answers(prepare_omr_input(binary, 'binary', template), template, config)
    assert len(result) == 20 and all(r['status'] == 'BLANK' for r in result)


def test_shuffled_template(template, config, b_binary):
    template['questions'].reverse()
    result = recognize_answers(255 - b_binary, template, config)
    assert [r['question'] for r in result] == list(range(1, 21))


def test_version_mismatch(template, config, b_binary):
    with pytest.raises(OMRValidationError, match='TEMPLATE_VERSION_MISMATCH'):
        recognize_answers(255-b_binary, template, config, template_id=template['template_id'], template_version='0.1')


def test_wrong_binary_size(template, config):
    with pytest.raises(OMRValidationError, match='INVALID_IMAGE_SIZE'):
        recognize_answers(np.zeros((1200,1700), np.uint8), template, config)


def test_non_binary_image(template, config, b_binary):
    b_binary[0,0] = 127
    with pytest.raises(OMRValidationError, match='INVALID_IMAGE'):
        recognize_answers(b_binary, template, config)


def test_simulated_marks(template, config, b_binary):
    image = b_binary.copy()
    expected = []
    for question in template['questions']:
        number = question['number']
        case = (number-1) % 5
        selected = 'ABCD'[((number-1)//5) % 4]
        other = 'ABCD'[('ABCD'.index(selected)+1) % 4]
        if case == 0:
            marks, status, answer = {selected: 245}, 'VALID', selected
        elif case == 1:
            marks, status, answer = {}, 'BLANK', None
        elif case == 2:
            marks, status, answer = {selected: 245, other: 230}, 'MULTIPLE', None
        elif case == 3:
            marks, status, answer = {selected: 65}, 'UNCERTAIN', None
        else:
            marks, status, answer = {selected: 245, other: 65}, 'UNCERTAIN', None
        for choice, count in marks.items():
            x,y,w,h = question['choices'][choice]['roi_xywh']
            rows, cols = np.unravel_index(np.arange(count), (h,w))
            image[y+rows,x+cols] = 0
        expected.append((number,status,answer))
    inverted = prepare_omr_input(image, 'binary', template)
    original = inverted.copy()
    results = recognize_answers(inverted, template, config,
                                template_id=template['template_id'], template_version=template['version'])
    assert [(r['question'],r['status'],r['answer']) for r in results] == expected
    assert np.array_equal(inverted, original)
