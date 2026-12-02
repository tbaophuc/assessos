"""B06. Draw the registered page corners, question frames and answer regions."""

import argparse
import json
from math import ceil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
QUESTION_COLOR = "#17734D"
ROI_COLOR = "#2366AD"
CENTER_COLOR = "#CC3828"
PAGE_COLOR = "#344B64"


def _draw_corners(draw, alignment):
    font = ImageFont.load_default(size=19)
    for index, (label, (x, y)) in enumerate(
        zip(alignment["corner_order"], alignment["page_corners_xy"]), start=1
    ):
        dx = 1 if label.endswith("L") else -1
        dy = 1 if label.startswith("T") else -1
        draw.line([(x + dx * 55, y), (x, y), (x, y + dy * 55)], fill=PAGE_COLOR, width=5)
        anchor = ("l" if dx == 1 else "r") + ("t" if dy == 1 else "b")
        draw.text((x + dx * 15, y + dy * 13), f"{index} {label}", font=font, fill=PAGE_COLOR, anchor=anchor)


def _draw_question(draw, question, order, margin, size):
    choices = [question["choices"][letter] for letter in order]
    xs, ys = zip(*(choice["center_xy"] for choice in choices))
    frame = (min(xs) - margin, min(ys) - margin, max(xs) + margin, max(ys) + margin)
    draw.rectangle(frame, outline=QUESTION_COLOR, width=2)
    for letter, choice in zip(order, choices):
        cx, cy = choice["center_xy"]
        x, y, w, h = choice["roi_xywh"]
        if not (0 <= x <= cx < x + w <= size[0] and 0 <= y <= cy < y + h <= size[1]):
            raise ValueError(f"Tâm hoặc vùng đọc sai tọa độ ở câu {question['number']}, ô {letter}.")
        draw.rectangle((x, y, x + w - 1, y + h - 1), outline=ROI_COLOR)
        draw.line((cx - 4, cy, cx + 4, cy), fill=CENTER_COLOR, width=1)
        draw.line((cx, cy - 4, cx, cy + 4), fill=CENTER_COLOR, width=1)


def draw_overlay(aligned, template, sheet_id):
    """Return an RGB Pillow image. The input may be a Pillow image or a 2D uint8 array."""
    if not sheet_id.strip():
        raise ValueError("Cần có mã phiếu để đối chiếu.")
    if not isinstance(aligned, Image.Image):
        aligned = Image.fromarray(aligned)
    expected = (template["aligned_image"]["width"], template["aligned_image"]["height"])
    if aligned.size != expected:
        raise ValueError(f"Ảnh có kích thước {aligned.size}, mẫu cần {expected}.")

    overlay = aligned.convert("RGB")
    draw = ImageDraw.Draw(overlay)
    width, height = overlay.size
    _draw_corners(draw, template["alignment"])
    font = ImageFont.load_default(size=22)
    title = f"ID {sheet_id.strip()}    /    B06    /    Form20 v{template['version']}"
    draw.text((width // 2, 50), title, anchor="mm", font=font, fill=PAGE_COLOR)

    order = template["layout"]["choice_order"]
    margin = ceil(template["bubble"]["outer_radius_px"]) + 2
    for question in template["questions"]:
        _draw_question(draw, question, order, margin, overlay.size)

    y = height - 95
    x = width // 2 - 273
    draw.rectangle((x, y - 8, x + 31, y + 8), outline=QUESTION_COLOR, width=2)
    draw.text((x + 40, y), "Question", anchor="lm", fill=PAGE_COLOR, font=font)
    x += 194
    draw.rectangle((x, y - 8, x + 16, y + 8), outline=ROI_COLOR, width=2)
    draw.text((x + 26, y), "Read region", anchor="lm", fill=PAGE_COLOR, font=font)
    x += 207
    draw.line((x - 6, y, x + 6, y), fill=CENTER_COLOR, width=2)
    draw.line((x, y - 6, x, y + 6), fill=CENTER_COLOR, width=2)
    draw.text((x + 15, y), "Cell center", anchor="lm", fill=PAGE_COLOR, font=font)
    return overlay


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", type=Path, default=ROOT / "output_b05/aligned.png")
    parser.add_argument("--template", type=Path, default=ROOT / "configs/sheet_template.json")
    parser.add_argument("--sheet-id", default="FORM20-DEMO-01")
    parser.add_argument("--out", type=Path, help="Đường dẫn PNG kết quả.")
    args = parser.parse_args()
    template = json.loads(args.template.read_text(encoding="utf-8"))
    with Image.open(args.image) as aligned:
        overlay = draw_overlay(aligned, template, args.sheet_id)
    filename_id = "".join(c if c.isalnum() or c in "-_" else "_" for c in args.sheet_id.strip())
    out = args.out or ROOT / "output_b06" / f"{filename_id}_overlay.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    overlay.save(out, format="PNG")
    print(out)


if __name__ == "__main__":
    main()
