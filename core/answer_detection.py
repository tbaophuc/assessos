"""Read answer bubbles from an aligned, inverted binary sheet."""

import math
from collections.abc import Mapping
from numbers import Real

import cv2
import numpy as np

from core.errors import OMRValidationError
from core.validation import (
    validate_dimensions as _validate_dimensions, validate_binary as _check_binary,
    validate_outer_radius, validate_template_metadata,
)

CHOICES = ("A", "B", "C", "D")


def validate_recognition_config(config: dict) -> None:
    if not isinstance(config, Mapping):
        raise OMRValidationError("INVALID_CONFIG", "Expected a recognition mapping.")
    keys = ("blank_threshold", "fill_threshold", "min_margin")
    if "inner_mask_ratio" in config:
        keys += ("inner_mask_ratio",)
    for key in keys:
        value = config.get(key)
        if isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(value):
            raise OMRValidationError("INVALID_CONFIG", f"Invalid value for {key}.")
    if not 0 < config["blank_threshold"] < config["fill_threshold"] <= 1:
        raise OMRValidationError("INVALID_CONFIG", "Require 0 < blank < fill <= 1.")
    if not 0 < config["min_margin"] <= 1:
        raise OMRValidationError("INVALID_CONFIG", "Require 0 < min_margin <= 1.")
    if "inner_mask_ratio" in config and not 0 < config["inner_mask_ratio"] < 1:
        raise OMRValidationError("INVALID_CONFIG", "Require 0 < inner_mask_ratio < 1.")


def classify_answer(question: int, fill_ratios: dict, recognition_config: dict) -> dict:
    """Return the seven-field recognition record without modifying the inputs."""
    validate_recognition_config(recognition_config)
    if type(question) is not int or question < 1:
        raise OMRValidationError("INVALID_RECOGNITIONS", "Question must be a positive integer.")
    if not isinstance(fill_ratios, Mapping) or set(fill_ratios) != set(CHOICES):
        raise OMRValidationError("INVALID_RECOGNITIONS", "Expected exactly A, B, C, D ratios.")

    ratios = {}
    for choice in CHOICES:
        value = fill_ratios[choice]
        if (isinstance(value, bool) or not isinstance(value, Real)
                or not math.isfinite(value) or not 0 <= value <= 1):
            raise OMRValidationError("INVALID_RECOGNITIONS", f"Invalid ratio for {choice}.")
        ratios[choice] = float(value)

    low = recognition_config["blank_threshold"]
    high = recognition_config["fill_threshold"]
    min_margin = recognition_config["min_margin"]
    ranked = sorted(CHOICES, key=ratios.__getitem__, reverse=True)
    best, second = ranked[:2]
    margin = ratios[best] - ratios[second]
    marked = [choice for choice in CHOICES if ratios[choice] >= high]
    answer = None

    if len(marked) >= 2:
        status = "MULTIPLE"
    elif ratios[best] < low:
        status = "BLANK"
    elif len(marked) != 1:
        status = "UNCERTAIN"
    elif ratios[second] >= low:
        status = "UNCERTAIN"
    elif margin < min_margin and not math.isclose(margin, min_margin, rel_tol=0, abs_tol=1e-12):
        status = "UNCERTAIN"
    else:
        status = "VALID"
        answer = best

    return {
        "question": question,
        "answer": answer,
        "status": status,
        "fill_ratios": ratios,
        "marked_choices": marked,
        "margin": margin,
        "needs_review": status == "UNCERTAIN",
    }


def _pixel_values(values, count):
    return isinstance(values, (list, tuple)) and len(values) == count and all(
        type(value) is int for value in values
    )


def _check_roi(roi, width, height):
    if not _pixel_values(roi, 4):
        raise OMRValidationError("INVALID_TEMPLATE", "ROI must be four integers (x, y, w, h).")
    x, y, w, h = roi
    if w <= 0 or h <= 0:
        raise OMRValidationError("INVALID_TEMPLATE", "ROI must have positive dimensions.")
    if x < 0 or y < 0 or x + w > width or y + h > height:
        raise OMRValidationError("ROI_OUT_OF_BOUNDS", f"ROI {roi} is outside the image.")


def validate_template(template):
    """Check B's template and return questions indexed by question number."""
    height, width = _validate_dimensions(template)
    layout = template.get("layout")
    bubble = template.get("bubble")
    if not isinstance(layout, Mapping) or not isinstance(bubble, Mapping):
        raise OMRValidationError("INVALID_TEMPLATE", "Missing layout or bubble section.")
    validate_outer_radius(bubble)
    count = layout.get("question_count")
    side = bubble.get("roi_side_px")
    if (type(count) is not int or count <= 0
            or layout.get("choice_order") != list(CHOICES)
            or bubble.get("roi_type") != "inner_square"
            or type(side) is not int or side < 3 or side % 2 == 0):
        raise OMRValidationError("INVALID_TEMPLATE", "Invalid question layout or square ROI.")
    if any(not isinstance(template.get(key), str) or not template[key].strip()
           for key in ("template_id", "version")):
        raise OMRValidationError("INVALID_TEMPLATE", "Missing template ID or version.")
    questions = template.get("questions")
    if not isinstance(questions, list) or len(questions) != count:
        raise OMRValidationError("INVALID_TEMPLATE", "Wrong number of questions.")

    indexed = {}
    regions = []
    for question in questions:
        if not isinstance(question, Mapping):
            raise OMRValidationError("INVALID_TEMPLATE", "Invalid question entry.")
        number = question.get("number")
        choices = question.get("choices")
        if type(number) is not int or not 1 <= number <= count or number in indexed:
            raise OMRValidationError("INVALID_TEMPLATE", "Invalid or duplicate question number.")
        if not isinstance(choices, Mapping) or set(choices) != set(CHOICES):
            raise OMRValidationError("INVALID_TEMPLATE", f"Question {number} needs A, B, C, D.")
        for choice in CHOICES:
            data = choices[choice]
            if not isinstance(data, Mapping):
                raise OMRValidationError("INVALID_TEMPLATE", "Invalid bubble entry.")
            center = data.get("center_xy")
            roi = data.get("roi_xywh")
            _check_roi(roi, width, height)
            x, y, w, h = roi
            if (w != side or h != side or not _pixel_values(center, 2)
                    or tuple(center) != (x + w // 2, y + h // 2)):
                raise OMRValidationError("INVALID_TEMPLATE", f"Incorrect ROI geometry: {number}{choice}.")
            for left, top, right, bottom in regions:
                if x < right and x + w > left and y < bottom and y + h > top:
                    raise OMRValidationError("INVALID_TEMPLATE", f"Overlapping ROI: {number}{choice}.")
            regions.append((x, y, x + w, y + h))
        indexed[number] = choices
    return indexed


def answer_centers(template, question_index):
    """Return the four B bubble definitions for a zero-based question index."""
    questions = validate_template(template)
    if type(question_index) is not int or not 0 <= question_index < len(questions):
        raise OMRValidationError("INVALID_TEMPLATE", "Question index out of range.")
    return questions[question_index + 1]


def extract_roi(image, roi_xywh):
    if not isinstance(image, np.ndarray) or image.ndim != 2 or image.size == 0:
        raise OMRValidationError("INVALID_IMAGE", "Expected a nonempty 2D image.")
    height, width = image.shape
    _check_roi(roi_xywh, width, height)
    x, y, w, h = roi_xywh
    return image[y:y+h, x:x+w]


def fill_fraction(roi):
    """Fraction of foreground pixels in the inner square ROI (ink = 255)."""
    _check_binary(roi)
    return cv2.countNonZero(roi) / roi.size


def recognize_answers(binary_image, template, recognition_config, *,
                      template_id=None, template_version=None):
    """Read all questions in order, without changing the input image."""
    questions = validate_template(template)
    validate_recognition_config(recognition_config)
    _check_binary(binary_image)
    if binary_image.shape != _validate_dimensions(template):
        raise OMRValidationError("INVALID_IMAGE_SIZE", "Image dimensions do not match template.")
    # If the caller supplies metadata, require both fields to match.
    if template_id is not None or template_version is not None:
        validate_template_metadata(template, template_id, template_version)

    results = []
    for number in sorted(questions):
        ratios = {}
        for choice in CHOICES:
            roi = extract_roi(binary_image, questions[number][choice]["roi_xywh"])
            ratios[choice] = fill_fraction(roi)
        results.append(classify_answer(number, ratios, recognition_config))
    return results
