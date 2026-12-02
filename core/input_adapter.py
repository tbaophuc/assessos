"""Normalize already-aligned images to an inverted uint8 binary mask."""
from collections.abc import Mapping
from numbers import Real
import math

import cv2
import numpy as np

from core.errors import OMRValidationError
from core.validation import validate_dimensions as _validate_dimensions
from core.validation import validate_binary, validate_uint8_image


DEFAULT_PREPROCESSING = {
    "method": "otsu",
    "block_size": 91,
    "c_value": 9.0,
}


def _validate_preprocessing(config):
    if not isinstance(config, Mapping):
        raise OMRValidationError("INVALID_CONFIG", "Expected a preprocessing mapping.")
    method = config.get("method")
    if method not in ("otsu", "adaptive_gaussian"):
        raise OMRValidationError("INVALID_CONFIG", "Unknown threshold method.")
    if method == "adaptive_gaussian":
        block = config.get("block_size")
        c = config.get("c_value")
        if type(block) is not int or block < 3 or block % 2 == 0:
            raise OMRValidationError("INVALID_CONFIG", "Block size must be an odd integer >= 3.")
        if isinstance(c, bool) or not isinstance(c, Real) or not math.isfinite(c):
            raise OMRValidationError("INVALID_CONFIG", "C must be a finite number.")
    return method


def prepare_omr_input(image: np.ndarray, image_mode: str, template: dict,
                      *, preprocessing_config: dict | None = None) -> np.ndarray:
    """Return a new (height, width) uint8 image: ink=255, paper=0.

    The image must already be aligned correctly by the caller. This function
    checks dimensions and pixel format, not orientation or physical layout.
    The caller must verify template ID/version and alignment status separately.
    """
    height, width = _validate_dimensions(template)
    if image_mode not in ("bgr", "gray", "binary", "binary_inv"):
        raise OMRValidationError("INVALID_IMAGE_MODE", "Use bgr, gray, binary, or binary_inv.")
    validate_uint8_image(image)
    if image_mode == "bgr":
        if image.ndim != 3 or image.shape[2] != 3:
            raise OMRValidationError("INVALID_IMAGE", "BGR requires 3 channels.")
    elif image.ndim != 2:
        raise OMRValidationError("INVALID_IMAGE", "Gray/binary images require a 2D array.")
    if image.shape[:2] != (height, width):
        raise OMRValidationError("INVALID_IMAGE_SIZE", f"Expected {width} x {height} pixels.")

    if image_mode in ("binary", "binary_inv"):
        validate_binary(image)
        return cv2.bitwise_not(image) if image_mode == "binary" else image.copy()

    config = DEFAULT_PREPROCESSING if preprocessing_config is None else preprocessing_config
    method = _validate_preprocessing(config)
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image_mode == "bgr" else image
    if method == "otsu":
        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)
    else:
        binary = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY_INV, config["block_size"], float(config["c_value"])
        )
    return binary
