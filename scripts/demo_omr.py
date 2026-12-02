"""Recognize the sheet supplied by B and optionally grade it."""
import argparse
import json
from collections import Counter
from pathlib import Path
import sys

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from core.image_pipeline import process_sheet
from core.input_adapter import prepare_omr_input
from core.answer_detection import recognize_answers
from core.grading import grade_answers, load_answer_key
from core.review import crop_question_row, load_corrections, review_and_regrade
from core.errors import OMRValidationError
from core.validation import load_unique_json
from utils.visualization import draw_graded_sheet


def read_image(path, flag=cv2.IMREAD_GRAYSCALE):
    try:
        data = np.frombuffer(path.read_bytes(), np.uint8)
        image = cv2.imdecode(data, flag) if data.size else None
    except (OSError, cv2.error) as exc:
        raise OMRValidationError('INVALID_IMAGE', f'Cannot read image: {path}') from exc
    if image is None:
        raise OMRValidationError('INVALID_IMAGE', f'Cannot decode image: {path}')
    return image


def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False), encoding='utf-8')
    print(f'Saved: {path}')


def save_image(path, image):
    path.parent.mkdir(parents=True, exist_ok=True)
    ok, encoded = cv2.imencode('.png', image)
    if not ok:
        raise OMRValidationError('INVALID_IMAGE', f'Cannot encode image: {path}')
    path.write_bytes(encoded.tobytes())


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument('image', nargs='?', type=Path, default=ROOT/'samples/phieu_nghieng.png')
    parser.add_argument('--mode', choices=['raw', 'binary', 'binary_inv', 'gray', 'bgr'], default='raw')
    parser.add_argument('--answer-key', type=Path, help='Optional JSON answer key')
    parser.add_argument('--corrections', type=Path, help='Optional manual corrections JSON')
    parser.add_argument('--aligned-image', type=Path, help='Matching aligned grayscale image for binary input')
    parser.add_argument('--visualize', action='store_true', help='Save annotated grading image')
    args = parser.parse_args()
    if args.visualize and args.answer_key is None:
        parser.error('--visualize requires --answer-key')
    if args.visualize and args.mode in ('binary', 'binary_inv') and args.aligned_image is None:
        parser.error('Visualizing binary input requires --aligned-image')
    if args.corrections is not None and args.answer_key is None:
        parser.error('--corrections requires --answer-key')
    if args.aligned_image is not None and args.mode not in ('binary', 'binary_inv'):
        parser.error('--aligned-image is only for binary input')
    if args.corrections is not None and args.mode in ('binary', 'binary_inv') and args.aligned_image is None:
        parser.error('Reviewing binary input requires --aligned-image')
    return args


def load_input(args):
    flag = cv2.IMREAD_COLOR if args.mode == 'bgr' else cv2.IMREAD_GRAYSCALE
    image = read_image(args.image, flag)
    mode = args.mode
    aligned = image if mode in ('gray', 'bgr') else None
    if args.aligned_image is not None:
        aligned = read_image(args.aligned_image)
    if mode == 'raw':
        try:
            aligned, image = process_sheet(image)
        except (ValueError, TypeError, cv2.error) as exc:
            raise OMRValidationError('ALIGNMENT_FAILED', str(exc)) from exc
        mode = 'binary'
    return aligned, image, mode


def main():
    args = parse_args()
    template = load_unique_json(ROOT/'configs/sheet_template.json', 'INVALID_TEMPLATE')
    config = load_unique_json(ROOT/'configs/omr.json', 'INVALID_CONFIG')
    aligned, image, mode = load_input(args)
    binary = prepare_omr_input(image, mode, template, preprocessing_config=config['preprocessing'])
    results = recognize_answers(binary, template, config['recognition'])
    for row in results:
        ratios = ' '.join(f'{k}={v:.3f}' for k,v in row['fill_ratios'].items())
        print(f"{row['question']:02d}: {row['answer'] or '-'} {row['status']:9s} {ratios}")
    print(dict(Counter(r['status'] for r in results)))
    output = ROOT/'outputs/recognition/results.json'
    save_json(output, results)

    if args.answer_key is not None:
        key = load_answer_key(args.answer_key, template['layout']['question_count'])
        grade = grade_answers(results, key, config['grading'], template=template)
        print(f"Correct: {grade['correct']}/{grade['total_questions']}")
        print(f"Wrong: {grade['wrong']}/{grade['total_questions']}")
        print(f"Final score: {grade['final_score']:.2f}")
        if grade['needs_review']:
            print(f"Optional review: {grade['uncertain']} uncertain question(s)")
        target = ROOT / 'outputs/grading/results.json'
        save_json(target, grade)

        effective, reviewed = results, []
        if args.corrections is not None:
            changes = load_corrections(args.corrections, grade['total_questions'])
            review = review_and_regrade(results, changes, key, config['grading'], template=template)
            target = ROOT / 'outputs/review/results.json'
            questions = set(changes) | {r['question'] for r in results if r['needs_review']}
            for number in sorted(questions):
                crop = crop_question_row(aligned, template, number)
                path = target.parent / f'question_{number:02d}.png'
                save_image(path, crop)
            final = review['grade']
            grade = final
            effective = review['effective_recognitions']
            reviewed = [row['question'] for row in review['corrections']]
            print(f"Reviewed questions: {len(review['corrections'])}")
            print(f"After review: {final['correct']} correct, {final['wrong']} wrong")
            print(f"Final score: {final['final_score']:.2f}")
            if final['needs_review']:
                print(f"Optional review: {final['uncertain']} uncertain question(s)")
            save_json(target, review)

        if args.visualize:
            annotated = draw_graded_sheet(aligned, template, effective, grade,
                                          reviewed_questions=reviewed,
                                          max_score=config['grading']['max_score'])
            target = ROOT / 'outputs/graded_images/graded_sheet.png'
            save_image(target, annotated)
            print(f'Saved: {target}')


if __name__ == '__main__':
    try:
        main()
    except OMRValidationError as exc:
        raise SystemExit(str(exc)) from exc
