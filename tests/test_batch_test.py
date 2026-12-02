from argparse import Namespace

import pytest

from scripts.batch_test import collect_cases, run, ROOT


def options(**changes):
    defaults = dict(source='synthetic', split='development', mode='raw',
                    input_dir=None, answer_key=None)
    return Namespace(**(defaults | changes))


def test_development_default():
    cases = collect_cases(options(), ROOT)
    assert len(cases) == 10
    assert all(split == 'development' for _, split, _, _ in cases)


def test_all_selects_both_splits_without_reading_images():
    cases = collect_cases(options(split='all'), ROOT)
    assert len(cases) == 20
    assert {case[1] for case in cases} == {'development', 'holdout'}


def test_member_d_filters_files(tmp_path):
    for name in ('a.PNG', 'b.jpg', 'notes.txt'):
        (tmp_path / name).touch()
    cases = collect_cases(options(source='member_d', input_dir=tmp_path), ROOT)
    assert [p.name for _, _, _, p in cases] == ['a.PNG', 'b.jpg']


def test_member_d_missing_directory(tmp_path):
    with pytest.raises(ValueError):
        collect_cases(options(source='member_d', input_dir=tmp_path / 'missing'), ROOT)


def test_member_d_saves_separate_runs_and_errors(tmp_path):
    import shutil
    shutil.copytree(ROOT / 'configs', tmp_path / 'configs')
    inputs = tmp_path / 'inputs'
    inputs.mkdir()
    shutil.copyfile(ROOT / 'samples/phieu_nghieng.png', inputs / 'valid.png')
    (inputs / 'broken.png').write_bytes(b'not a png')
    args = options(source='member_d', input_dir=inputs,
                   answer_key=tmp_path / 'configs/answer_key.json')
    first, rows = run(args, tmp_path)
    assert first.parent == tmp_path / 'outputs/batch_tests/member_d'
    assert [r['state'] for r in rows] == ['ERROR', 'OK']
    assert (first / '001_broken/error.json').is_file()
    assert (first / '002_valid/graded_sheet.png').is_file()
    assert (first / 'summary.csv').is_file()
    second, _ = run(args, tmp_path)
    assert second != first
    assert first.is_dir()
