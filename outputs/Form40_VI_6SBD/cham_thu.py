import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from core.answer_detection import recognize_answers
from core.grading import grade_answers, load_answer_key
from core.input_adapter import prepare_omr_input
from scripts.demo_omr import read_image, save_image
from utils.visualization import draw_graded_sheet


def main():
    parser = argparse.ArgumentParser(description="Grade an aligned Form40 demo PNG")
    parser.add_argument("image", type=Path, nargs="?", default=HERE / "02_phieu_da_to.png")
    parser.add_argument("--out", type=Path, default=HERE / "ket_qua")
    args = parser.parse_args()
    template = json.loads((ROOT / "configs/sheet_template_40.json").read_text(encoding="utf-8"))
    config = json.loads((ROOT / "configs/omr.json").read_text())
    key = load_answer_key(HERE / "dap_an_40.json", 40)
    image = read_image(args.image)
    binary = prepare_omr_input(image, "gray", template, preprocessing_config=config["preprocessing"])
    rows = recognize_answers(binary, template, config["recognition"])
    grade = grade_answers(rows, key, config["grading"], template=template)
    args.out.mkdir(exist_ok=True, parents=True)
    save_image(args.out / "phieu_da_cham.png", draw_graded_sheet(image, template, rows, grade))
    (args.out / "ket_qua.json").write_text(json.dumps({"source": args.image.name,
        "recognitions": rows, "grade": grade}, indent=2), encoding="utf-8")
    print(f"{len(rows)} questions | {grade['correct']} correct | score {grade['final_score']}/10")


if __name__ == "__main__":
    main()
