import json
from pathlib import Path

import cv2
import numpy as np
import pytest

from core.answer_detection import classify_answer, recognize_answers, validate_template
from core.errors import OMRValidationError
from core.input_adapter import prepare_omr_input
from core.integration import recognize_aligned_sheet
from core.grading import grade_answers, load_answer_key
from scripts.demo_omr import read_image

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def sample():
    template = json.loads((ROOT / 'configs/sheet_template.json').read_text())
    config = json.loads((ROOT / 'configs/omr.json').read_text())
    aligned = cv2.imread(str(ROOT / 'output_b05/aligned.png'), cv2.IMREAD_GRAYSCALE)
    binary = cv2.imread(str(ROOT / 'output_b05/binary.png'), cv2.IMREAD_GRAYSCALE)
    return template, config, aligned, binary


def integrated(sample, **changes):
    template, config, aligned, binary = sample
    args = dict(aligned_image=aligned, image=binary, image_mode='binary',
                template=template, recognition_config=config['recognition'],
                alignment_ok=True, template_id=template['template_id'],
                template_version=template['version'])
    args.update(changes)
    return recognize_aligned_sheet(**args)


@pytest.mark.parametrize('values', [
    [0, 0, 0, 0], [.3, .02, .03, .04], [.1, 0, 0, 0],
    [.8, .2, 0, 0], [.8, .4, 0, 0], [.29, .01, .01, .01],
])
def test_old_and_new_recognition_config(sample, values):
    _, config, _, _ = sample
    current = config['recognition']
    legacy = dict(current, inner_mask_ratio=.65)
    ratios = dict(zip('ABCD', values))
    assert classify_answer(1, ratios, current) == classify_answer(1, ratios, legacy)


def test_reject_zero_blank_threshold(sample):
    _, config, _, _ = sample
    with pytest.raises(OMRValidationError, match='INVALID_CONFIG'):
        classify_answer(1, dict.fromkeys('ABCD', 0), dict(config['recognition'], blank_threshold=0))


@pytest.mark.parametrize('radius', [None, 0, -1, True, float('nan'), '14.5'])
def test_bad_outer_radius(sample, radius):
    template, _, _, _ = sample
    template['bubble']['outer_radius_px'] = radius
    with pytest.raises(OMRValidationError, match='INVALID_TEMPLATE'):
        validate_template(template)


def test_missing_outer_radius(sample):
    template, _, _, _ = sample
    del template['bubble']['outer_radius_px']
    with pytest.raises(OMRValidationError, match='INVALID_TEMPLATE'):
        validate_template(template)


def test_integrated_blank_matches_legacy(sample):
    template, config, aligned, binary = sample
    before = aligned.copy(), binary.copy()
    legacy = recognize_answers(prepare_omr_input(binary, 'binary', template),
                               template, config['recognition'])
    rows = integrated(sample)
    assert rows == legacy
    assert len(rows) == 20 and all(row['status'] == 'BLANK' for row in rows)
    key = load_answer_key(ROOT / 'configs/answer_key.json', 20)
    grade = grade_answers(rows, key, config['grading'], template=template)
    assert (grade['correct'], grade['wrong'], grade['final_score']) == (0, 20, 0)
    assert np.array_equal(aligned, before[0]) and np.array_equal(binary, before[1])


@pytest.mark.parametrize('changes,code', [
    ({'alignment_ok': False}, 'ALIGNMENT_FAILED'),
    ({'alignment_ok': None}, 'ALIGNMENT_FAILED'),
    ({'alignment_ok': 1}, 'ALIGNMENT_FAILED'),
    ({'template_id': None}, 'TEMPLATE_VERSION_MISMATCH'),
    ({'template_id': 'wrong'}, 'TEMPLATE_VERSION_MISMATCH'),
    ({'template_version': None}, 'TEMPLATE_VERSION_MISMATCH'),
    ({'template_version': '0.1'}, 'TEMPLATE_VERSION_MISMATCH'),
    ({'aligned_image': None}, 'INVALID_IMAGE'),
    ({'aligned_image': np.zeros((10, 10), np.uint8)}, 'INVALID_IMAGE_SIZE'),
    ({'image': np.zeros((10, 10), np.uint8)}, 'INVALID_IMAGE_SIZE'),
    ({'image': None}, 'INVALID_IMAGE'),
])
def test_integration_rejects_bad_input(sample, changes, code):
    with pytest.raises(OMRValidationError) as exc:
        integrated(sample, **changes)
    assert exc.value.code == code


@pytest.mark.parametrize('contents', [b'', b'not an image', None])
def test_read_invalid_image(tmp_path, contents):
    path = tmp_path / 'bad.png'
    if contents is not None:
        path.write_bytes(contents)
    with pytest.raises(OMRValidationError, match='INVALID_IMAGE'):
        read_image(path)
