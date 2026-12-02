"""Shared validation for Member C modules."""
import json
import math
from collections.abc import Mapping
from pathlib import Path

import numpy as np

from core.errors import OMRValidationError


def validate_dimensions(template):
    """Validate only image dimensions; full ROI validation belongs to C02."""
    if not isinstance(template, Mapping):
        raise OMRValidationError("INVALID_TEMPLATE", "Expected a template mapping.")
    if "aligned_image" in template:
        size = template["aligned_image"]
        if not isinstance(size, Mapping):
            raise OMRValidationError("INVALID_TEMPLATE", "Invalid aligned_image.")
        width, height = size.get("width"), size.get("height")
        if ("image_width" in template and template["image_width"] != width
                or "image_height" in template and template["image_height"] != height):
            raise OMRValidationError("INVALID_TEMPLATE", "Conflicting image dimensions.")
    else:
        width = template.get("image_width")
        height = template.get("image_height")
    if type(width) is not int or type(height) is not int or min(width, height) <= 0:
        raise OMRValidationError("INVALID_TEMPLATE", "Image dimensions must be positive integers.")
    return height, width


def validate_uint8_image(image):
    if not isinstance(image, np.ndarray) or image.size == 0 or image.dtype != np.uint8:
        raise OMRValidationError('INVALID_IMAGE', 'Expected a nonempty uint8 NumPy array.')


def validate_binary(image):
    validate_uint8_image(image)
    if image.ndim != 2 or not np.all((image == 0) | (image == 255)):
        raise OMRValidationError('INVALID_IMAGE', 'Expected a 2D uint8 binary image (0/255).')


def validate_aligned_image(image, template):
    validate_uint8_image(image)
    if not (image.ndim == 2 or (image.ndim == 3 and image.shape[2] == 3)):
        raise OMRValidationError('INVALID_IMAGE', 'Expected aligned uint8 grayscale or BGR image.')
    height, width = validate_dimensions(template)
    if image.shape[:2] != (height, width):
        raise OMRValidationError('INVALID_IMAGE_SIZE', 'Aligned image does not match template.')
    return height, width


def validate_outer_radius(bubble):
    radius = bubble.get('outer_radius_px')
    if type(radius) not in (int, float) or not math.isfinite(radius) or radius <= 0:
        raise OMRValidationError('INVALID_TEMPLATE', 'Invalid outer bubble radius.')
    return radius


def validate_template_metadata(template, template_id, template_version):
    if (not isinstance(template_id, str) or not template_id.strip()
            or not isinstance(template_version, str) or not template_version.strip()
            or template_id != template.get('template_id')
            or template_version != template.get('version')):
        raise OMRValidationError('TEMPLATE_VERSION_MISMATCH', 'Template ID/version missing or mismatched.')


def load_unique_json(path, error_code):
    def unique_pairs(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise OMRValidationError(error_code, f'Duplicate JSON key: {key}.')
            result[key] = value
        return result

    try:
        return json.loads(Path(path).read_text(encoding='utf-8-sig'), object_pairs_hook=unique_pairs)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise OMRValidationError(error_code, f'Cannot read JSON: {exc}') from exc
