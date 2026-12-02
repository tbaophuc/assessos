"""Grayscale, Gaussian smoothing and thresholding for 8-bit OMR sheets."""

from numbers import Integral

import cv2
import numpy as np


def _validate_image(image, *, gray_only=False):
    if not isinstance(image, np.ndarray):
        raise TypeError("Expected a NumPy image array.")
    if image.size == 0:
        raise ValueError("The image is empty.")
    if image.dtype != np.uint8:
        raise TypeError("Expected an 8-bit image (dtype uint8).")
    if gray_only and image.ndim != 2:
        raise ValueError("This step expects a single-channel grayscale image.")


def to_grayscale(image):
    """Accept grayscale, BGR or BGRA input. Composite transparent pixels on white."""
    _validate_image(image)
    if image.ndim == 2:
        return image.copy()
    if image.ndim != 3 or image.shape[2] not in (1, 3, 4):
        raise ValueError("Expected 1, 3 (BGR) or 4 (BGRA) channels.")
    if image.shape[2] == 1:
        return image[:, :, 0].copy()
    if image.shape[2] == 3:
        return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    gray = cv2.cvtColor(image, cv2.COLOR_BGRA2GRAY).astype(np.uint16)
    alpha = image[:, :, 3].astype(np.uint16)
    return ((gray * alpha + 255 * (255 - alpha) + 127) // 255).astype(np.uint8)


def gaussian_blur(gray, kernel_size=3):
    """Smooth a grayscale image with a positive odd-sized Gaussian kernel."""
    _validate_image(gray, gray_only=True)
    if not isinstance(kernel_size, Integral) or isinstance(kernel_size, bool):
        raise TypeError("kernel_size must be an integer.")
    if kernel_size < 1 or kernel_size % 2 == 0:
        raise ValueError("kernel_size must be a positive odd integer.")
    size = int(kernel_size)
    return cv2.GaussianBlur(gray, (size, size), 0, borderType=cv2.BORDER_REPLICATE)


def binarize(gray, cutoff=None):
    """Produce dark ink (0) on white paper (255). Otsu chooses the default cutoff."""
    _validate_image(gray, gray_only=True)
    mode = cv2.THRESH_BINARY
    if cutoff is None:
        cutoff = 0
        mode |= cv2.THRESH_OTSU
    elif not isinstance(cutoff, Integral) or isinstance(cutoff, bool):
        raise TypeError("cutoff must be an integer from 0 to 255.")
    elif not 0 <= cutoff <= 255:
        raise ValueError("cutoff must be between 0 and 255.")
    _, binary = cv2.threshold(gray, int(cutoff), 255, mode)
    return binary
