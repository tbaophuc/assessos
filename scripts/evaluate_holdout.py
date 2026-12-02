"""C11 one-time synthetic Holdout evaluation; never overwrites an existing run."""
import hashlib
import json
import platform
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import cv2
import numpy as np

from scripts.evaluate_omr import evaluate, read_csv
from scripts.tune_thresholds import write_csv

ROOT = Path(__file__).resolve().parents[1]


def main():
    output = ROOT / 'reports/c11_holdout'
    output.mkdir(exist_ok=False)
    config = (ROOT / 'configs/omr.json').read_bytes()
    proposal = json.loads((ROOT / 'reports/c08_development/candidate_config.json').read_text())
    current = json.loads(config)
    if current['recognition'] != proposal['recognition'] or current['version'] != '0.4-c08-locked':
        raise ValueError('Active configuration does not match the approved C08 candidate.')
    paths = [ROOT / 'configs/omr.json', ROOT / 'configs/sheet_template.json',
             ROOT / 'dataset/manifest.csv', ROOT / 'dataset/ground_truth.csv',
             Path(__file__), ROOT / 'scripts/evaluate_omr.py']
    paths.extend(sorted((ROOT / 'core').glob('*.py')))
    for row in read_csv(ROOT / 'dataset/manifest.csv'):
        if row['split'] == 'holdout':
            paths.extend(ROOT / 'dataset' / row[key] for key in ('raw_path', 'aligned_path'))
    hashes = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    lock = dict(locked_at_utc=datetime.now(timezone.utc).isoformat(),
                config_version=current['version'], label_policy='intent', split='holdout',
                python=platform.python_version(), opencv=cv2.__version__, numpy=np.__version__,
                sha256=hashes, policy='No threshold selection or tuning from this evaluation.')
    (output / 'locked_config.json').write_bytes(config)
    (output / 'lock.json').write_text(json.dumps(lock, indent=2), encoding='utf-8')
    for mode in ('raw', 'aligned'):
        start = time.perf_counter()
        rows, summary = evaluate(ROOT, 'intent', mode, split='holdout')
        summary.update(elapsed_seconds=time.perf_counter() - start,
                       config_version=current['version'],
                       incorrect_valid=sum(r['predicted_status'] == 'VALID' and not r['exact_match'] for r in rows),
                       confusion=dict(Counter(r['expected_status']+' -> '+r['predicted_status'] for r in rows)))
        write_csv(output / (mode + '.csv'), rows)
        (output / (mode + '_summary.json')).write_text(json.dumps(summary, indent=2), encoding='utf-8')
        print(json.dumps(summary, indent=2))
    if any(hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest for name, digest in hashes.items()):
        raise RuntimeError('Inputs changed during evaluation; results are not certified.')
    (output / 'completed.json').write_text(json.dumps(dict(
        completed_at_utc=datetime.now(timezone.utc).isoformat(), all_input_hashes_unchanged=True)))


if __name__ == '__main__':
    main()
