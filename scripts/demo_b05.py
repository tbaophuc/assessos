from pathlib import Path
import sys

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from core.image_pipeline import process_sheet


def main():
    path = ROOT / "samples" / "phieu_nghieng.png"
    data = np.frombuffer(path.read_bytes(), dtype=np.uint8)
    image = cv2.imdecode(data, cv2.IMREAD_GRAYSCALE)
    if image is None:
        raise ValueError(f"Không đọc được {path.name}")
    aligned, binary = process_sheet(image)
    for name, array in (("aligned", aligned), ("binary", binary)):
        height, width = array.shape
        print(f"{name}: {width} x {height} px, {array.dtype}")
    print(f"Giá trị ảnh nhị phân: {np.unique(binary).tolist()}")


if __name__ == "__main__":
    main()
