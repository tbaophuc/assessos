import json
from collections import Counter
from pathlib import Path

import numpy as np
import pytest

from core.answer_detection import validate_template, recognize_answers
from core.image_pipeline import process_sheet
from core.input_adapter import prepare_omr_input
from scripts.demo_omr import read_image
from scripts.generate_test_data import fill_sheet, camera_image, PROFILES
from scripts.evaluate_omr import compare, read_csv

ROOT = Path(__file__).resolve().parents[1]


def test_manifest_and_labels():
    manifest = read_csv(ROOT/'dataset/manifest.csv')
    truth = read_csv(ROOT/'dataset/ground_truth.csv')
    assert Counter(r['split'] for r in manifest) == {'development':10, 'holdout':10}
    assert Counter(r['split'] for r in truth) == {'development':200, 'holdout':200}
    assert len({(r['sheet_id'], r['question']) for r in truth}) == 400
    assert len({r['sheet_id'] for r in manifest}) == 20
    for sheet in manifest:
        rows = [r for r in truth if r['sheet_id'] == sheet['sheet_id']]
        assert sorted(int(r['question']) for r in rows) == list(range(1, 21))
        assert Counter(r['expected_status'] for r in rows) == {
            'VALID':14, 'BLANK':3, 'MULTIPLE':2, 'UNCERTAIN':1}
        for mode in ('raw','aligned'):
            assert (ROOT/'dataset'/sheet[f'{mode}_path']).is_file()
    assert {r['seed'] for r in manifest if r['split']=='development'}.isdisjoint(
        {r['seed'] for r in manifest if r['split']=='holdout'})


@pytest.fixture(scope='module')
def source():
    template = json.loads((ROOT/'configs/sheet_template.json').read_text())
    config = json.loads((ROOT/'configs/omr.json').read_text())
    base = read_image(ROOT/'output_b05/aligned.png')
    return template, config, base


def test_reproducible_marks(source):
    template, _, base = source
    before = base.copy()
    a, labels_a = fill_sheet(base, validate_template(template), np.random.default_rng(123))
    b, labels_b = fill_sheet(base, validate_template(template), np.random.default_rng(123))
    assert np.array_equal(a,b) and labels_a == labels_b
    assert np.array_equal(base,before)
    assert not np.array_equal(a,base)
    assert len(labels_a) == 20


@pytest.mark.parametrize('profile', PROFILES)
def test_pipeline_smoke_on_separate_seed(source, profile):
    template, config, base = source
    rng = np.random.default_rng(9001)
    image, _ = fill_sheet(base, validate_template(template), rng)
    raw = camera_image(image, profile, rng)
    assert raw.shape == (1940,1440) and raw.dtype == np.uint8
    aligned, binary = process_sheet(raw)
    inv = prepare_omr_input(binary,'binary',template)
    result = recognize_answers(inv,template,config['recognition'])
    assert aligned.shape == base.shape
    assert [r['question'] for r in result] == list(range(1,21))


@pytest.mark.parametrize('policy,predicted,match', [
    ('intent', {'status':'VALID','answer':'B'}, True),
    ('intent', {'status':'VALID','answer':'A'}, False),
    ('intent', {'status':'UNCERTAIN','answer':None}, False),
    ('strict', {'status':'UNCERTAIN','answer':None}, True),
    ('strict', None, False),
])
def test_compare(policy,predicted,match):
    expected = dict(expected_status='VALID', expected_answer='B',
                    strict_status='UNCERTAIN', strict_answer='')
    assert compare(expected,predicted,policy)[2] == match


def test_evaluator_development_only_and_failed_sheet(monkeypatch, source):
    from scripts import evaluate_omr as evaluator
    template, _, base = source
    paths = []

    def fake_read(path):
        paths.append(path)
        assert 'development' in path.parts
        if path.stem == 'dev_01':
            raise ValueError('simulated read failure')
        return base

    monkeypatch.setattr(evaluator, 'read_image', fake_read)
    rows, summary = evaluator.evaluate(ROOT, 'intent', 'aligned')
    assert len(paths) == 10 and len(rows) == 200
    assert summary['failed_sheets'] == ['dev_01']
    assert summary['processed_questions'] == 180
    assert sum(r['predicted_status']=='PIPELINE_ERROR' for r in rows) == 20
    assert all(r['exact_match']==0 for r in rows if r['sheet_id']=='dev_01')
