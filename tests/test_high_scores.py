import json
from pathlib import Path

import numpy as np
import pytest

from core.grading import load_answer_key
from scripts.demo_omr import read_image, save_image
from scripts.batch_test import process_image
from scripts.demo_high_scores import CASES, make_sheet
from scripts.generate_test_data import camera_image

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize('mode', ['aligned', 'raw'])
@pytest.mark.parametrize('name,count,mixed', CASES)
def test_known_score_through_images(tmp_path, mode, name, count, mixed):
    template = json.loads((ROOT / 'configs/sheet_template.json').read_text())
    config = json.loads((ROOT / 'configs/omr.json').read_text())
    key = load_answer_key(ROOT / 'configs/answer_key.json', 20)
    base = read_image(ROOT / 'output_b05/aligned.png')
    before = base.copy()
    image, expected = make_sheet(base, template, key, count, mixed)
    assert np.array_equal(base, before)
    if mode == 'raw':
        image = camera_image(image, 'perspective', np.random.default_rng(20261123))
    path = tmp_path / 'input.png'
    save_image(path, image)
    rows, grade, _ = process_image(path, mode, template, config, key)
    assert [(r['question'], r['status'], r['answer']) for r in rows] == [
        (r['question'], r['status'], r['answer']) for r in expected]
    assert grade['correct'] == count and grade['wrong'] == 20-count
    assert grade['final_score'] == count*.5
    assert [r['points'] for r in grade['items']] == [r['points'] for r in expected]
    if mixed:
        assert (grade['blank'], grade['multiple'], grade['uncertain']) == (1, 1, 1)
