"""C08: tune recognition thresholds on archived Development ratios only.

Never opens Holdout images or labels. Does not modify the active configuration.
Raw exact matches are the primary objective; aligned matches cannot regress.
Neither mode may increase incorrect VALID predictions relative to baseline.
Ties prefer fewer incorrect VALIDs, then aligned matches, then baseline proximity.
"""
import csv
import hashlib
import json
from itertools import product
from pathlib import Path

from core.answer_detection import classify_answer

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / 'reports/c07_baseline_20261122'


def score(rows, config):
    details = []
    for row in rows:
        item = dict(row)
        if row['predicted_status'] == 'PIPELINE_ERROR':
            status, answer = 'PIPELINE_ERROR', ''
        else:
            prediction = classify_answer(int(row['question']),
                {c: float(row['ratio_' + c]) for c in 'ABCD'}, config)
            status, answer = prediction['status'], prediction['answer'] or ''
        item.update(predicted_status=status, predicted_answer=answer,
                    exact_match=int((status, answer) == (row['expected_status'], row['expected_answer'])))
        details.append(item)
    return dict(questions=len(details), matched=sum(r['exact_match'] for r in details),
                incorrect_valid=sum(r['predicted_status'] == 'VALID' and not r['exact_match'] for r in details),
                uncertain=sum(r['predicted_status'] == 'UNCERTAIN' for r in details),
                pipeline_errors=sum(r['predicted_status'] == 'PIPELINE_ERROR' for r in details)), details


def write_csv(path, rows):
    with path.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    baseline_config = json.loads((BASELINE / 'omr.json').read_text())
    baseline = baseline_config['recognition']
    datasets, hashes = {}, {}
    for mode, filename in [('raw', 'recognition_v1.csv'), ('aligned', 'recognition_v1_aligned.csv')]:
        path = BASELINE / filename
        with path.open(encoding='utf-8', newline='') as stream:
            rows = list(csv.DictReader(stream))
        expected_ids = {(f'dev_{i:02}', str(q)) for i in range(1, 11) for q in range(1, 21)}
        if (len(rows) != 200 or {(r['sheet_id'], r['question']) for r in rows} != expected_ids
                or any(r['label_policy'] != 'intent' or r['mode'] != mode for r in rows)):
            raise ValueError('Expected archived intent Development results only.')
        datasets[mode] = rows
        hashes[filename] = hashlib.sha256(path.read_bytes()).hexdigest()
    original = {m: score(rows, baseline)[0] for m, rows in datasets.items()}
    for mode, rows in datasets.items():
        _, replay = score(rows, baseline)
        if any((a['predicted_status'], a['predicted_answer'], int(a['exact_match'])) !=
               (b['predicted_status'], b['predicted_answer'], b['exact_match']) for a, b in zip(rows, replay)):
            raise ValueError('Baseline replay differs; stop tuning.')
    grid = dict(blank_threshold=[.02, .04, .06, .08, .10, .12, .15],
                fill_threshold=[.15, .20, .25, .30, .35, .40, .45],
                min_margin=[.05, .10, .15, .20, .25])
    candidates = []
    for values in product(*grid.values()):
        config = dict(zip(grid, values))
        if config['blank_threshold'] >= config['fill_threshold']:
            continue
        metrics = {m: score(rows, config)[0] for m, rows in datasets.items()}
        eligible = all(metrics[m]['matched'] >= original[m]['matched'] and
                       metrics[m]['incorrect_valid'] <= original[m]['incorrect_valid'] for m in datasets)
        candidates.append(dict(config=config, metrics=metrics, eligible=eligible))
    def rank(candidate):
        metrics, config = candidate['metrics'], candidate['config']
        return (-metrics['raw']['matched'], metrics['raw']['incorrect_valid'],
                metrics['aligned']['incorrect_valid'], -metrics['aligned']['matched'],
                sum(abs(config[k] - baseline[k]) for k in baseline),
                tuple(config.values()))
    selected = min((c for c in candidates if c['eligible']), key=rank)
    output = ROOT / 'reports/c08_development'
    output.mkdir(exist_ok=False)
    write_csv(output / 'grid.csv', [dict(**c['config'], eligible=c['eligible'],
              **{m+'_'+k: v for m, metrics in c['metrics'].items() for k, v in metrics.items()}) for c in candidates])
    for mode, rows in datasets.items():
        _, details = score(rows, selected['config'])
        write_csv(output / (mode + '_selected.csv'), details)
    proposal = dict(baseline_config, recognition=selected['config'])
    (output / 'candidate_config.json').write_text(json.dumps(proposal, indent=2), encoding='utf-8')
    summary = dict(split='development', synthetic=True, label_policy='intent',
                   holdout_evaluated=False, active_config_modified=False,
                   baseline=original, selected=selected, grid=grid,
                   candidates=len(candidates), source_sha256=hashes,
                   script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (output / 'summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
