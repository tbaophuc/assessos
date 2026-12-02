"""Generate reproducible synthetic sheets from B's blank aligned image."""
import csv
import json
from pathlib import Path

import cv2
import numpy as np

from core.answer_detection import CHOICES, validate_template
from scripts.demo_omr import read_image, save_image

ROOT = Path(__file__).resolve().parents[1]
PROFILES = ('clean', 'perspective', 'lighting', 'blur_noise', 'combined')
SCENARIOS = ('dark', 'dark', 'dark', 'dark', 'dark', 'dark', 'dark', 'dark',
             'light', 'light', 'offset', 'offset', 'blank', 'blank',
             'multiple', 'multiple', 'erased_blank', 'erased_other',
             'erased_other', 'ambiguous')


def mark(image, center, rng, kind):
    x, y = center
    if kind == 'offset':
        x += int(rng.choice([-5, 5]))
        y += int(rng.choice([-3, 3]))
    radius = int(rng.integers(9, 12))
    if kind == 'light':
        shade = int(rng.integers(125, 205))
    elif kind == 'erased':
        shade = int(rng.integers(190, 241))
        radius = int(rng.integers(5, 10))
    elif kind == 'partial':
        shade = int(rng.integers(45, 115))
        radius = int(rng.integers(3, 6))
    else:
        shade = int(rng.integers(15, 75))
    # Work on a small patch so the existing form and its outline stay intact.
    area = image[y-15:y+16, x-15:x+16]
    mask = np.zeros(area.shape, np.uint8)
    cv2.ellipse(mask, (15, 15), (radius, max(3, radius-1)),
                int(rng.integers(0, 180)), 0, 360, 255, -1, cv2.LINE_AA)
    texture = np.clip(shade + rng.normal(0, 9, area.shape), 0, 255)
    dark = np.minimum(area, texture)
    alpha = mask.astype(np.float32) / 255
    area[:] = np.rint(area * (1-alpha) + dark * alpha).astype(np.uint8)


def fill_sheet(base, questions, rng):
    image = base.copy()
    scenarios = rng.permutation(SCENARIOS)
    rows = []
    for number, scenario in zip(sorted(questions), scenarios):
        a, b = rng.choice(CHOICES, 2, replace=False).tolist()
        status, answer = 'VALID', a
        marks = []
        if scenario in ('dark', 'light', 'offset'):
            marks = [(a, scenario)]
        elif scenario == 'blank':
            status, answer = 'BLANK', ''
        elif scenario == 'multiple':
            marks = [(a, 'dark'), (b, 'dark')]
            status, answer = 'MULTIPLE', ''
        elif scenario == 'erased_blank':
            marks = [(a, 'erased')]
            status, answer = 'BLANK', ''
        elif scenario == 'erased_other':
            marks = [(a, 'dark'), (b, 'erased')]
        elif scenario == 'ambiguous':
            marks = [(a, 'dark'), (b, 'partial')]
            status, answer = 'UNCERTAIN', ''
        for choice, kind in marks:
            mark(image, questions[number][choice]['center_xy'], rng, kind)
        # Both label policies are scenario-based, never based on OMR ratios.
        strict_status, strict_answer = status, answer
        if scenario in ('light', 'erased_blank', 'erased_other'):
            strict_status, strict_answer = 'UNCERTAIN', ''
        rows.append(dict(question=number, scenario=str(scenario),
                         marks=';'.join(f'{c}:{k}' for c,k in marks),
                         expected_status=status, expected_answer=answer,
                         strict_status=strict_status, strict_answer=strict_answer))
    return image, rows


def camera_image(image, profile, rng):
    h, w = image.shape
    # Keep a visible page outline on a dark background for B's detector.
    canvas_w, canvas_h = w+240, h+240
    source = np.float32([[0, 0], [w-1, 0], [w-1, h-1], [0, h-1]])
    target = source + np.float32([120, 120])
    if profile in ('perspective', 'combined'):
        target += rng.integers(-70, 71, (4, 2)).astype(np.float32)
    matrix = cv2.getPerspectiveTransform(source, target)
    raw = cv2.warpPerspective(image, matrix, (canvas_w, canvas_h),
                              borderValue=35)
    if profile in ('lighting', 'combined'):
        x = np.linspace(0, 1, canvas_w, dtype=np.float32)[None, :]
        y = np.linspace(0, 1, canvas_h, dtype=np.float32)[:, None]
        if rng.integers(0, 2):
            x = 1-x
        strength = float(rng.uniform(.18, .35))
        raw = np.clip(raw * (1-strength*(.7*x+.3*y)), 0, 255).astype(np.uint8)
    if profile in ('blur_noise', 'combined'):
        raw = cv2.GaussianBlur(raw, (5, 5), float(rng.uniform(.7, 1.4)))
        # Integer sensor-like noise; PNG remains lossless.
        noise = rng.normal(0, float(rng.uniform(2, 5)), raw.shape)
        raw = np.clip(raw.astype(np.float32)+noise, 0, 255).astype(np.uint8)
    return raw


def generate(root=ROOT):
    template = json.loads((root/'configs/sheet_template.json').read_text(encoding='utf-8'))
    questions = validate_template(template)
    base = read_image(root/'output_b05/aligned.png')
    if base.shape != (template['aligned_image']['height'], template['aligned_image']['width']):
        raise ValueError('Blank base does not match the template.')
    dataset = root/'dataset'
    truth, manifest = [], []
    for split, seed in [('development', 20261120), ('holdout', 20261121)]:
        rng = np.random.default_rng(seed)
        for i in range(10):
            sheet_id = f'{split[:3]}_{i+1:02d}'
            profile = PROFILES[i % len(PROFILES)]
            aligned, rows = fill_sheet(base, questions, rng)
            raw = camera_image(aligned, profile, rng)
            aligned_path = f'{split}/aligned/{sheet_id}.png'
            raw_path = f'{split}/raw/{sheet_id}.png'
            save_image(dataset/aligned_path, aligned)
            save_image(dataset/raw_path, raw)
            manifest.append(dict(sheet_id=sheet_id, split=split, profile=profile,
                                 aligned_path=aligned_path, raw_path=raw_path, seed=seed))
            truth.extend(dict(sheet_id=sheet_id, split=split, profile=profile, **row)
                         for row in rows)
    for name, rows in [('ground_truth.csv', truth), ('manifest.csv', manifest)]:
        with (dataset/name).open('w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    print(f'Generated {len(manifest)} cases, {len(truth)} question labels.')


if __name__ == '__main__':
    generate()
