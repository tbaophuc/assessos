"""B+C+D smoke test on the known upright B blank sample and DEMO key only."""
import json
import gc
import tempfile
from pathlib import Path

from core.db_adapter import save_new_submission
from core.grading import grade_answers
from core.image_pipeline import process_sheet
from core.integration import recognize_aligned_sheet
from database.repository import OMRRepository
from scripts.demo_omr import read_image

ROOT = Path(__file__).resolve().parents[1]


def main():
    template = json.loads((ROOT / 'configs/sheet_template.json').read_text())
    config = json.loads((ROOT / 'configs/omr.json').read_text())
    key = json.loads((ROOT / 'configs/answer_key.json').read_text())
    source = ROOT / 'samples/phieu_nghieng.png'
    aligned, binary = process_sheet(read_image(source))
    # This flag applies only to this known upright fixture, never arbitrary uploads.
    rows = recognize_aligned_sheet(aligned, binary, 'binary', template, config['recognition'],
                                   alignment_ok=True, template_id=template['template_id'],
                                   template_version=template['version'])
    grade = grade_answers(rows, key, config['grading'], template=template)
    with tempfile.TemporaryDirectory(prefix='omr_c05_') as directory:
        repo = OMRRepository(Path(directory) / 'smoke.db')
        result = save_new_submission(
            repo, rows, grade,
            dict(submission_id='DEMO-BLANK-01', exam_code='DEMO', source_image=str(source),
                 template_id=template['template_id'], template_version=template['version'],
                 key_version='demo-v1'),
            template=template, config=config, answer_key=key, alignment_ok=True,
            archive_dir=Path(directory) / 'raw')
        saved = repo.get_by_id('DEMO-BLANK-01')
        assert saved == result['submission'] and len(saved['questions']) == 20
        assert saved['total_score'] == grade['final_score']
        print(f"B+C+D round-trip OK: {len(saved['questions'])} questions, score {saved['total_score']}/10")
        # D's readback uses sqlite context managers without explicit close.
        # Collect released connections before Windows removes the temporary DB.
        gc.collect()
    print('Demo key only; temporary database and archive removed.')


if __name__ == '__main__':
    main()
