from scripts.tune_thresholds import score


def row(status='UNCERTAIN', answer='', predicted='VALID'):
    return dict(question='1', expected_status=status, expected_answer=answer,
                predicted_status=predicted, predicted_answer='A', exact_match='0',
                ratio_A='.99', ratio_B='.0969', ratio_C='0', ratio_D='0')


def test_secondary_trace_becomes_uncertain_without_mutating_input():
    source = row()
    old, _ = score([source], dict(blank_threshold=.1, fill_threshold=.3, min_margin=.15))
    new, detail = score([source], dict(blank_threshold=.08, fill_threshold=.3, min_margin=.15))
    assert old['incorrect_valid'] == 1 and old['matched'] == 0
    assert new['incorrect_valid'] == 0 and new['matched'] == 1
    assert detail[0]['predicted_status'] == 'UNCERTAIN'
    assert source['predicted_status'] == 'VALID'


def test_pipeline_failure_stays_in_denominator_without_reading_ratios():
    source = row(status='VALID', answer='A', predicted='PIPELINE_ERROR')
    for choice in 'ABCD':
        source['ratio_' + choice] = ''
    metrics, _ = score([source], dict(blank_threshold=.08, fill_threshold=.3, min_margin=.15))
    assert metrics['questions'] == 1 and metrics['matched'] == 0
    assert metrics['pipeline_errors'] == 1


def test_wrong_answer_with_correct_status_is_not_an_exact_match():
    source = row(status='VALID', answer='D')
    source['ratio_B'] = '0'
    metrics, _ = score([source], dict(blank_threshold=.08, fill_threshold=.3, min_margin=.15))
    assert metrics['matched'] == 0 and metrics['incorrect_valid'] == 1
