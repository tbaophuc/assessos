import copy
import json
import sqlite3
from pathlib import Path

import pytest

from core.answer_detection import classify_answer
from core.db_adapter import save_new_submission
from core.grading import grade_answers
from database.repository import OMRRepository

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def case(tmp_path):
    template = json.loads((ROOT / 'configs/sheet_template.json').read_text())
    config = json.loads((ROOT / 'configs/omr.json').read_text())
    key = {i: 'A' for i in range(1, 21)}
    patterns = [[.9, 0, 0, 0], [0, .9, 0, 0], [0, 0, 0, 0], [.9, .8, 0, 0], [.9, .2, 0, 0]]
    rows = [classify_answer(i, dict(zip('ABCD', patterns[(i-1) % 5])), config['recognition'])
            for i in range(1, 21)]
    return dict(repository=OMRRepository(tmp_path / 'test.db'), recognitions=rows,
                grade=grade_answers(rows, key, config['grading'], template=template),
                metadata=dict(submission_id='TEST-01', exam_code='DEMO', source_image='test.png',
                              template_id=template['template_id'], template_version=template['version'],
                              key_version='demo-v1'),
                template=template, config=config, answer_key=key, alignment_ok=True,
                archive_dir=tmp_path / 'archives')


def test_round_trip_preserves_evidence_and_versions(case):
    before = copy.deepcopy(case['recognitions'])
    result = save_new_submission(**case)
    saved = OMRRepository(case['repository'].db_path).get_by_id('TEST-01')
    assert saved == result['submission']
    assert saved['total_score'] == 2 and saved['is_reviewed'] is False
    assert len(saved['questions']) == 20
    for row, stored in zip(before, saved['questions']):
        assert stored['fill_ratio'] == max(row['fill_ratios'].values())
        assert stored['status'] == row['status']
        if row['status'] != 'VALID':
            assert stored['is_correct'] is False and stored['score_delta'] == 0
    archive = json.loads(Path(result['archive_path']).read_text(encoding='utf-8'))
    assert archive['raw_recognitions'] == before == case['recognitions']
    assert archive['grade']['wrong'] == 16
    with sqlite3.connect(case['repository'].db_path) as conn:
        assert conn.execute('SELECT template_version, key_version FROM submissions').fetchone() == ('0.2', 'demo-v1')


@pytest.mark.parametrize('bad', ['alignment', 'score', 'metadata', 'template', 'raw', 'missing', 'review'])
def test_invalid_input_never_saved(case, bad):
    if bad == 'alignment':
        case['alignment_ok'] = False
    elif bad == 'score':
        case['grade']['final_score'] = 10
    elif bad == 'metadata':
        case['metadata']['exam_code'] = ''
    elif bad == 'template':
        case['metadata']['template_version'] = 'other'
    elif bad == 'raw':
        case['recognitions'][0]['margin'] = .01
    elif bad == 'missing':
        case['recognitions'].pop()
    else:
        case['metadata']['is_reviewed'] = True
    with pytest.raises((ValueError, KeyError)):
        save_new_submission(**case)
    assert case['repository'].get_by_id('TEST-01') is None
    assert not case['archive_dir'].exists()


def test_duplicate_keeps_original_and_one_archive(case):
    first = save_new_submission(**case)
    with pytest.raises(ValueError, match='already exists'):
        save_new_submission(**case)
    assert case['repository'].get_by_id('TEST-01') == first['submission']
    assert len(list(case['archive_dir'].glob('*.json'))) == 1


def test_archive_failure_prevents_database_write(case):
    case['archive_dir'].write_text('not a directory')
    with pytest.raises(OSError):
        save_new_submission(**case)
    assert case['repository'].get_by_id('TEST-01') is None


def test_database_failure_preserves_attempt_evidence(case, monkeypatch):
    def fail(payload):
        raise RuntimeError('database unavailable')
    monkeypatch.setattr(case['repository'], 'save_submission', fail)
    with pytest.raises(RuntimeError, match='attempt evidence retained'):
        save_new_submission(**case)
    assert case['repository'].get_by_id('TEST-01') is None
    assert len(list(case['archive_dir'].glob('*.json'))) == 1


def test_reopen_review_and_reject_stale_changes(case):
    from core.db_adapter import save_submission_review
    save_new_submission(**case)
    repo = case['repository']
    def correct(answer, revision):
        return save_submission_review(repo, 'TEST-01', {3: {
            'answer': answer, 'status': 'VALID', 'reason': 'Checked paper'
        }}, expected_revision=revision)
    correct('A', 0)
    reopened = OMRRepository(repo.db_path).get_by_id('TEST-01')
    assert reopened['total_score'] == 2.5 and reopened['is_reviewed']
    assert reopened['questions'][2]['selected_option'] == 'A'
    first = reopened['review_history'][0]
    assert first['previous_score'] == 2
    assert first['corrections'][0]['original_status'] == 'BLANK'
    assert first['corrections'][0]['reason'] == 'Checked paper'
    with pytest.raises(ValueError, match='revision changed'):
        correct('B', 0)
    assert repo.get_by_id('TEST-01') == reopened
    second = correct('B', 1)
    assert second['total_score'] == 2 and len(second['review_history']) == 2
    assert second['review_history'][1]['corrections'][0]['original_answer'] == 'A'


def test_review_legacy_submission(case):
    from core.db_adapter import save_submission_review
    result = save_new_submission(**case)
    repo = case['repository']
    with sqlite3.connect(repo.db_path) as conn:
        conn.execute('DELETE FROM submission_evidence')
    changes = {3: {'answer': 'A', 'status': 'VALID', 'reason': 'Checked paper'}}
    with pytest.raises(ValueError, match='matching archive'):
        save_submission_review(repo, 'TEST-01', changes, expected_revision=0)
    reviewed = save_submission_review(repo, 'TEST-01', changes, expected_revision=0,
                                      archive_path=result['archive_path'])
    assert reviewed['total_score'] == 2.5 and reviewed['is_reviewed']


def test_export_reopened_review(case):
    import numpy as np
    from core.db_adapter import save_submission_review
    from scripts.export_saved_sheet import render_saved_submission
    repo = case['repository']
    save_new_submission(**case)
    sheet = np.full((1700, 1200), 255, dtype=np.uint8)
    before, original, revision = render_saved_submission(repo.db_path, 'TEST-01', sheet)
    assert revision == 0 and original == case['grade']
    save_submission_review(repo, 'TEST-01', {3: {
        'answer': 'A', 'status': 'VALID', 'reason': 'Checked paper'
    }}, expected_revision=0)
    after, grade, revision = render_saved_submission(repo.db_path, 'TEST-01', sheet)
    assert revision == 1 and grade['final_score'] == 2.5
    assert grade['items'][2]['answer'] == 'A'
    x, y = case['template']['questions'][2]['choices']['A']['center_xy']
    assert np.any(before[y-24:y+25, x-24:x+25] != after[y-24:y+25, x-24:x+25])
