"""Batch smoke test; keep outputs separate by data source and run."""
import argparse
import csv
import json
from datetime import datetime
from pathlib import Path

import cv2

from core.answer_detection import recognize_answers
from core.errors import OMRValidationError
from core.grading import grade_answers, load_answer_key
from core.image_pipeline import process_sheet
from core.input_adapter import prepare_omr_input
from core.preprocessing import gaussian_blur, binarize
from core.validation import load_unique_json
from scripts.demo_omr import read_image, save_image
from utils.visualization import draw_graded_sheet

ROOT = Path(__file__).resolve().parents[1]


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False), encoding='utf-8')


def collect_cases(args, root):
    if args.source == 'synthetic':
        if args.input_dir:
            raise ValueError('Synthetic cases use dataset/manifest.csv.')
        dataset = root / 'dataset'
        with (dataset / 'manifest.csv').open(newline='', encoding='utf-8') as f:
            rows = list(csv.DictReader(f))
        selected = [r for r in rows if args.split == 'all' or r['split'] == 'development']
        expected_count = 20 if args.split == 'all' else 10
        if len(selected) != expected_count:
            raise ValueError(f'Expected {expected_count} synthetic cases.')
        return [(r['sheet_id'], r['split'], r['profile'], dataset / r[f'{args.mode}_path'])
                for r in selected]
    if args.input_dir is None or not args.input_dir.is_dir():
        raise ValueError('Member D requires an existing --input-dir.')
    if args.split != 'development':
        raise ValueError('--split all is only for synthetic data.')
    paths = sorted(p for p in args.input_dir.iterdir()
                   if p.is_file() and p.suffix.lower() in ('.png', '.jpg', '.jpeg', '.bmp', '.tif', '.tiff'))
    return [(f'{i:03d}_{p.stem}', 'member_d', '', p) for i, p in enumerate(paths, 1)]


def process_image(path, mode, template, config, key):
    image = read_image(path)
    if mode == 'raw':
        aligned, binary = process_sheet(image)
    else:
        aligned = image
        binary = binarize(gaussian_blur(aligned))
    binary = prepare_omr_input(binary, 'binary', template,
                               preprocessing_config=config['preprocessing'])
    results = recognize_answers(binary, template, config['recognition'])
    grade = grade_answers(results, key, config['grading'], template=template)
    overlay = draw_graded_sheet(aligned, template, results, grade,
                                max_score=config['grading']['max_score'])
    return results, grade, overlay


def run(args, root=ROOT):
    cases = collect_cases(args, root)
    if not cases:
        raise ValueError('No input images found.')
    template = load_unique_json(root / 'configs/sheet_template.json', 'INVALID_TEMPLATE')
    config = load_unique_json(root / 'configs/omr.json', 'INVALID_CONFIG')
    key_path = args.answer_key or root / 'configs/answer_key.json'
    key = load_answer_key(key_path, template['layout']['question_count'])
    stamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    target = root / 'outputs' / 'batch_tests' / args.source / stamp
    target.mkdir(parents=True, exist_ok=False)
    write_json(target / 'run_config.json', dict(source=args.source, split=args.split if args.source == 'synthetic' else None,
               mode=args.mode, cases=len(cases), template=template, config=config, answer_key=key,
               answer_key_path=str(key_path), purpose='smoke_test_not_accuracy'))
    rows = []
    for sheet_id, split, profile, path in cases:
        folder = target / sheet_id
        folder.mkdir()
        row = dict(sheet_id=sheet_id, split=split, profile=profile, image=str(path),
                   state='OK', correct='', wrong='', blank='', multiple='', uncertain='', final_score='', error='')
        try:
            results, grade, overlay = process_image(path, args.mode, template, config, key)
            write_json(folder / 'recognition.json', results)
            write_json(folder / 'grading.json', grade)
            save_image(folder / 'graded_sheet.png', overlay)
            for field in ('correct', 'wrong', 'blank', 'multiple', 'uncertain', 'final_score'):
                row[field] = grade[field]
        except (OMRValidationError, ValueError, TypeError, cv2.error, OSError) as exc:
            row.update(state='ERROR', error=str(exc))
            write_json(folder / 'error.json', {'error': str(exc)})
        rows.append(row)
        print(f"{sheet_id}: {row['state']} score={row['final_score']} {row['error']}")
    with (target / 'summary.csv').open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    done = sum(row['state'] == 'OK' for row in rows)
    print(f'Processed: {done}/{len(rows)}; failed: {len(rows)-done}')
    print(f'Saved: {target}')
    return target, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', choices=['synthetic', 'member_d'], default='synthetic')
    parser.add_argument('--split', choices=['development', 'all'], default='development')
    parser.add_argument('--mode', choices=['raw', 'aligned'], default='raw')
    parser.add_argument('--input-dir', type=Path)
    parser.add_argument('--answer-key', type=Path)
    args = parser.parse_args()
    if args.source == 'member_d' and args.answer_key is None:
        parser.error('Member D requires an explicit answer key (demo or official).')
    if args.source == 'synthetic' and args.split == 'all':
        print('Warning: this runs holdout images. Do not use their results to tune thresholds.')
    try:
        _, rows = run(args)
    except (ValueError, OMRValidationError, OSError) as exc:
        parser.exit(1, f'{exc}\n')
    if any(row['state'] != 'OK' for row in rows):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
