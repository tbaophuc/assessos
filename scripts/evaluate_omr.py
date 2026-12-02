"""Evaluate C07 development cases. Holdout is reserved for C11."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

import cv2

from core.answer_detection import recognize_answers
from core.errors import OMRValidationError
from core.image_pipeline import process_sheet
from core.preprocessing import binarize, gaussian_blur
from core.input_adapter import prepare_omr_input
from scripts.demo_omr import read_image

ROOT = Path(__file__).resolve().parents[1]


def read_csv(path):
    with path.open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def compare(expected, predicted, policy):
    prefix = 'expected' if policy == 'intent' else 'strict'
    status = expected[f'{prefix}_status']
    answer = expected[f'{prefix}_answer'] or None
    match = predicted is not None and (predicted['status'], predicted['answer']) == (status, answer)
    return status, answer, match


def evaluate(root, policy, mode, *, split='development'):
    if policy not in ('intent', 'strict') or mode not in ('aligned', 'raw'):
        raise ValueError('Invalid evaluation policy or mode.')
    if split not in ('development', 'holdout'):
        raise ValueError('Invalid evaluation split.')
    template = json.loads((root/'configs/sheet_template.json').read_text(encoding='utf-8'))
    config = json.loads((root/'configs/omr.json').read_text(encoding='utf-8'))
    dataset = root/'dataset'
    manifest = [r for r in read_csv(dataset/'manifest.csv') if r['split'] == split]
    labels = [r for r in read_csv(dataset/'ground_truth.csv') if r['split'] == split]
    truth = {(r['sheet_id'], int(r['question'])): r for r in labels}
    ids = {r['sheet_id'] for r in manifest}
    expected = {(sheet_id, q) for sheet_id in ids for q in range(1, 21)}
    if (len(manifest) != 10 or len(ids) != 10 or len(labels) != 200
            or len(truth) != 200 or set(truth) != expected):
        raise ValueError('Evaluation requires 10 unique cases and 200 unique matching labels.')
    rows, failures = [], []
    for sheet in manifest:
        sheet_id = sheet['sheet_id']
        error = ''
        try:
            image = read_image(dataset/sheet[f'{mode}_path'])
            if mode == 'raw':
                _, source = process_sheet(image)
                image_mode = 'binary'
            else:
                source, image_mode = binarize(gaussian_blur(image)), 'binary'
            binary = prepare_omr_input(source, image_mode, template,
                                       preprocessing_config=config['preprocessing'])
            results = recognize_answers(binary, template, config['recognition'])
            predicted = {r['question']:r for r in results}
        except (OMRValidationError, ValueError, TypeError, cv2.error) as exc:
            predicted = {}
            error = str(exc)
            failures.append(sheet_id)
        for number in range(1, template['layout']['question_count']+1):
            expected = truth[sheet_id, number]
            result = predicted.get(number)
            status, answer, match = compare(expected, result, policy)
            rows.append(dict(sheet_id=sheet_id, profile=sheet['profile'], question=number,
                             scenario=expected['scenario'], label_policy=policy, mode=mode,
                             expected_status=status, expected_answer=answer or '',
                             predicted_status=result['status'] if result else 'PIPELINE_ERROR',
                             predicted_answer=(result['answer'] or '') if result else '',
                             exact_match=int(match),
                             **{f'ratio_{c}':result['fill_ratios'][c] if result else '' for c in 'ABCD'},
                             error=error))
    matched = sum(r['exact_match'] for r in rows)
    processed = [r for r in rows if r['predicted_status'] != 'PIPELINE_ERROR']
    summary = dict(split=split, synthetic=True, label_policy=policy, mode=mode,
                   cases=len(manifest), questions=len(rows), matched=matched,
                   exact_accuracy=matched/len(rows), failed_sheets=failures,
                   processed_questions=len(processed),
                   uncertain_rate_processed=(sum(r['predicted_status']=='UNCERTAIN' for r in processed)
                                             /len(processed) if processed else None),
                   predicted_counts=dict(Counter(r['predicted_status'] for r in rows)),
                   recognition_config=config['recognition'])
    return rows, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--label-policy', choices=['intent', 'strict'], required=True)
    parser.add_argument('--mode', choices=['raw', 'aligned'], default='raw')
    args = parser.parse_args()
    rows, summary = evaluate(ROOT, args.label_policy, args.mode)
    reports = ROOT/'reports'
    reports.mkdir(exist_ok=True)
    name = 'recognition_v1' if args.mode == 'raw' else 'recognition_v1_aligned'
    with (reports/f'{name}.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (reports/f'{name}_summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
