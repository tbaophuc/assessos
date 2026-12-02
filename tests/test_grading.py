import copy
import json
from pathlib import Path

import cv2
import pytest

from core.answer_detection import classify_answer, recognize_answers
from core.errors import OMRValidationError
from core.grading import calculate_score, grade_answers, load_answer_key, validate_answer_key
from core.input_adapter import prepare_omr_input

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def template():
    return json.loads((ROOT / 'configs/sheet_template.json').read_text())


@pytest.fixture
def config():
    return json.loads((ROOT / 'configs/omr.json').read_text())


@pytest.fixture
def key():
    return {i: 'A' for i in range(1, 21)}


@pytest.fixture
def rows(config):
    patterns = ([.9, 0, 0, 0], [.0, .9, 0, 0], [0, 0, 0, 0], [.9, .8, 0, 0], [.9, .2, 0, 0])
    return [classify_answer(i, dict(zip('ABCD', patterns[i-1 if i <= 5 else 0])), config['recognition'])
            for i in range(1, 21)]


def test_mixed_grade(rows, key, config, template):
    before = copy.deepcopy(rows)
    result = grade_answers(rows[::-1], key, config['grading'], template=template)
    assert [result[k] for k in ('correct', 'wrong', 'blank', 'multiple', 'uncertain')] == [16, 4, 1, 1, 1]
    assert result['provisional_score'] == 8.0
    assert result['final_score'] == 8.0 and result['needs_review']
    assert [r['points'] for r in result['items'][:5]] == [.5, 0, 0, 0, 0]
    assert [r['result'] for r in result['items'][:5]] == ['CORRECT', 'WRONG', 'WRONG', 'WRONG', 'WRONG']
    assert [r['question'] for r in result['items']] == list(range(1, 21))
    assert rows == before
    json.dumps(result, allow_nan=False)


@pytest.mark.parametrize('answer,status,expected', [('A','VALID',10), ('B','VALID',0), (None,'BLANK',0), (None,'MULTIPLE',0)])
def test_final_score(answer, status, expected, key, config, template):
    rows = [{'question': i, 'answer': answer, 'status': status, 'needs_review': False} for i in key]
    result = grade_answers(rows, key, config['grading'], template=template)
    assert result['final_score'] == expected
    assert result['provisional_score'] == expected
    assert not result['needs_review']


def test_json_keys(key):
    assert validate_answer_key({str(i): a for i, a in key.items()}, 20) == key


@pytest.mark.parametrize('change', ['missing','extra','collision','bool','invalid','leading_zero','non_string'])
def test_bad_key(change, key):
    if change == 'missing': del key[20]
    elif change == 'extra': key[21] = 'B'
    elif change == 'collision': key['1'] = 'A'
    elif change == 'bool': del key[1]; key[True] = 'A'
    elif change == 'invalid': key[1] = 'E'
    elif change == 'leading_zero': del key[1]; key['01'] = 'A'
    else: key[1] = ['A']
    with pytest.raises(OMRValidationError, match='INVALID_ANSWER_KEY'):
        validate_answer_key(key, 20)


def test_duplicate_json(tmp_path):
    path = tmp_path / 'key.json'
    path.write_text('{"1":"A", "1":"B"}')
    with pytest.raises(OMRValidationError, match='INVALID_ANSWER_KEY'):
        load_answer_key(path, 1)


def test_load_key(tmp_path, key):
    path = tmp_path / 'key.json'
    path.write_text(json.dumps(key))
    assert load_answer_key(path, 20) == key


@pytest.mark.parametrize('change', ['missing','duplicate','out_of_range','bad_status','bad_answer','missing_answer','review_flag'])
def test_bad_recognitions(change, rows, key, config, template):
    if change == 'missing': rows.pop()
    elif change == 'duplicate': rows[1]['question'] = 1
    elif change == 'out_of_range': rows[0]['question'] = 21
    elif change == 'bad_status': rows[0]['status'] = 'UNKNOWN'
    elif change == 'bad_answer': rows[2]['answer'] = 'A'
    elif change == 'missing_answer': del rows[2]['answer']
    else: rows[4]['needs_review'] = False
    with pytest.raises(OMRValidationError, match='INVALID_RECOGNITIONS'):
        grade_answers(rows, key, config['grading'], template=template)


@pytest.mark.parametrize('field,value', [('max_score',0),('max_score',float('nan')),('max_score',True),('blank_score',1),('multiple_score',1),('review_uncertain','false')])
def test_bad_config(field, value, rows, key, config, template):
    config['grading'][field] = value
    with pytest.raises(OMRValidationError, match='INVALID_CONFIG'):
        grade_answers(rows, key, config['grading'], template=template)


def test_template_count_independent(rows, key, config, template):
    with pytest.raises(OMRValidationError, match='INVALID_ANSWER_KEY'):
        grade_answers(rows[:19], {i: key[i] for i in range(1,20)}, config['grading'], template=template)


def test_score_formula():
    assert calculate_score(17, 20) == 8.5
    assert calculate_score(3, 4, 100) == 75
    with pytest.raises(OMRValidationError):
        calculate_score(1, 0)


def test_b_blank_sheet(template, config):
    binary = cv2.imread(str(ROOT/'output_b05/binary.png'), cv2.IMREAD_GRAYSCALE)
    binary = prepare_omr_input(binary, 'binary', template)
    rows = recognize_answers(binary, template, config['recognition'])
    key = load_answer_key(ROOT/'configs/answer_key.json', 20)
    result = grade_answers(rows, key, config['grading'], template=template)
    assert result['blank'] == result['wrong'] == 20
    assert result['final_score'] == 0
    assert not result['needs_review']


@pytest.mark.parametrize('legacy_flag', [True, False, None])
def test_all_uncertain_still_has_final_score(config, key, template, legacy_flag):
    grading = config['grading']
    if legacy_flag is None:
        grading.pop('review_uncertain')
    else:
        grading['review_uncertain'] = legacy_flag
    rows = [classify_answer(i, dict.fromkeys('ABCD', .2), config['recognition'])
            for i in key]
    result = grade_answers(rows, key, grading, template=template)
    assert result['correct'] == 0
    assert result['wrong'] == result['uncertain'] == 20
    assert result['final_score'] == result['provisional_score'] == 0
    assert result['needs_review']  # Suggestion, not a scoring gate.
    assert all(item['result'] == 'WRONG' and item['points'] == 0
               for item in result['items'])


def test_wrong_includes_diagnostic_counts(rows, key, config, template):
    result = grade_answers(rows, key, config['grading'], template=template)
    assert result['correct'] + result['wrong'] == result['total_questions']
    valid_wrong = sum(item['status'] == 'VALID' and item['result'] == 'WRONG'
                      for item in result['items'])
    assert result['wrong'] == valid_wrong + result['blank'] + result['multiple'] + result['uncertain']
    assert sum(item['points'] for item in result['items']) == result['final_score']
