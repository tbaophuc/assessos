"""Known-score synthetic demos, separate from Development and Holdout."""
import csv
import json
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

from core.grading import load_answer_key
from scripts.demo_omr import read_image, save_image
from scripts.batch_test import process_image, write_json
from scripts.generate_test_data import camera_image

ROOT = Path(__file__).resolve().parents[1]
CASES = [('score_80', 16, False), ('score_85', 17, False),
         ('score_90', 18, False), ('score_95', 19, False),
         ('score_100', 20, False), ('score_80_mixed', 16, True)]


def make_sheet(base, template, key, correct_count, mixed=False):
    """Draw intentional marks and return independently planned ground truth."""
    if template['layout']['question_count'] != 20 or not 0 <= correct_count <= 20:
        raise ValueError('Expected Form20 and 0..20 correct answers.')
    if mixed and correct_count != 16:
        raise ValueError('Mixed example requires 16 correct answers.')
    image = base.copy()
    labels = []
    for question in sorted(template['questions'], key=lambda q: q['number']):
        number = question['number']
        correct = key[number]
        other = next(c for c in 'ABCD' if c != correct)
        status, answer = 'VALID', correct if number <= correct_count else other
        marks = [(answer, 11)]
        if mixed and number == 18:
            status, answer, marks = 'BLANK', None, []
        elif mixed and number == 19:
            status, answer, marks = 'MULTIPLE', None, [(correct, 11), (other, 11)]
        elif mixed and number == 20:
            status, answer, marks = 'UNCERTAIN', None, [(correct, 11), (other, 4)]
        for choice, radius in marks:
            cv2.circle(image, tuple(question['choices'][choice]['center_xy']), radius, 0, -1)
        labels.append(dict(question=number, status=status, answer=answer,
                           correct_answer=correct, points=.5 if number <= correct_count else 0))
    return image, labels


def main():
    template = json.loads((ROOT / 'configs/sheet_template.json').read_text())
    config = json.loads((ROOT / 'configs/omr.json').read_text())
    key = load_answer_key(ROOT / 'configs/answer_key.json', 20)
    base = read_image(ROOT / 'output_b05/aligned.png')
    output = ROOT / 'outputs/high_score_tests' / datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / 'run_config.json', dict(purpose='known_score_synthetic_demo_not_accuracy',
               template=template, config=config, answer_key=key, seed=20261123,
               modes=['aligned', 'raw'], profile='perspective'))
    summary = []
    for index, (name, correct_count, mixed) in enumerate(CASES):
        folder = output / name
        folder.mkdir()
        aligned, labels = make_sheet(base, template, key, correct_count, mixed)
        raw = camera_image(aligned, 'perspective', np.random.default_rng(20261123 + index))
        write_json(folder / 'expected.json', dict(questions=labels, correct=correct_count,
                                                  score=correct_count * .5))
        for mode, image in [('aligned', aligned), ('raw', raw)]:
            target = folder / mode
            target.mkdir()
            source = target / 'input.png'
            save_image(source, image)
            rows, grade, overlay = process_image(source, mode, template, config, key)
            write_json(target / 'recognition.json', rows)
            write_json(target / 'grading.json', grade)
            save_image(target / 'graded_sheet.png', overlay)
            matched = sum((r['question'], r['status'], r['answer']) ==
                          (e['question'], e['status'], e['answer']) for r, e in zip(rows, labels))
            passed = matched == 20 and grade['correct'] == correct_count and grade['final_score'] == correct_count * .5
            summary.append(dict(case=name, mode=mode, expected_score=correct_count * .5,
                                actual_score=grade['final_score'], correct=grade['correct'],
                                exact_questions=matched, passed=passed))
            print(f"{name} {mode}: {grade['final_score']}/10; expected {correct_count*.5}; pass={passed}")
    with (output / 'summary.csv').open('w', newline='', encoding='utf-8-sig') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)
    print(f'Saved: {output}')
    if not all(row['passed'] for row in summary):
        raise SystemExit('Known-score verification failed; inspect saved outputs.')


if __name__ == '__main__':
    main()
