"""B05. Produce the registered grayscale image and its binary mask."""

import cv2

from .preprocessing import binarize, gaussian_blur, to_grayscale
from .sheet_detection import align_sheet, tim_khung_phieu


def process_sheet(image):
    """Return (aligned, binary), both uint8 arrays of shape (1700, 1200).

    Input uses OpenCV grayscale, BGR or BGRA channel order. The binary mask
    uses zero for dark ink and 255 for white paper.
    """
    gray = to_grayscale(image)
    edges = cv2.Canny(gaussian_blur(gray), 50, 150)
    aligned = align_sheet(gray, tim_khung_phieu(edges))
    binary = binarize(gaussian_blur(aligned))
    return aligned, binary
