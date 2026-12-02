"""Build a labeled synthetic example on B's blank aligned image."""
import json
from pathlib import Path

import cv2

from core.answer_detection import recognize_answers
from core.grading import load_answer_key
from core.input_adapter import prepare_omr_input
from core.review import review_and_regrade
from utils.visualization import draw_graded_sheet, FONT

ROOT = Path(__file__).resolve().parents[1]


def main():
    template = json.loads((ROOT / 'configs/sheet_template.json').read_text(encoding='utf-8'))
    config = json.loads((ROOT / 'configs/omr.json').read_text(encoding='utf-8'))
    key = load_answer_key(ROOT / 'configs/answer_key.json', template['layout']['question_count'])
    image = cv2.imread(str(ROOT / 'output_b05/aligned.png'), cv2.IMREAD_GRAYSCALE)
    for q in template['questions']:
        number = q['number']
        correct = key[number]
        other = next(c for c in 'ABCD' if c != correct)
        patterns = [[(correct, 12)], [(other, 12)], [], [(correct, 12), (other, 12)],
                    [(correct, 12), (other, 4)], [(correct, 4)]]
        for choice, radius in patterns[(number - 1) % len(patterns)]:
            cv2.circle(image, tuple(q['choices'][choice]['center_xy']), radius, 0, -1)

    binary = prepare_omr_input(image, 'gray', template, preprocessing_config=config['preprocessing'])
    rows = recognize_answers(binary, template, config['recognition'])
    changes = {5: {'answer': key[5], 'status': 'VALID', 'reason': 'Synthetic demo only'}}
    review = review_and_regrade(rows, changes, key, config['grading'], template=template)
    output = draw_graded_sheet(image, template, review['effective_recognitions'], review['grade'],
                               reviewed_questions=list(changes), max_score=config['grading']['max_score'])
    cv2.putText(output, 'SYNTHETIC MARKS - DEMO ONLY', (24, output.shape[0] - 10),
                FONT, .6, (30, 30, 30), 1, cv2.LINE_AA)
    folder = ROOT / 'outputs/graded_images'
    folder.mkdir(parents=True, exist_ok=True)
    ok, encoded = cv2.imencode('.png', output)
    if not ok:
        raise RuntimeError('Cannot encode demo image.')
    (folder / 'mixed_demo.png').write_bytes(encoded.tobytes())
    (folder / 'mixed_demo_results.json').write_text(json.dumps(review, indent=2), encoding='utf-8')
    print(f'Saved: {folder / "mixed_demo.png"}')


if __name__ == '__main__':
    main()
