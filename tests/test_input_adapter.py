import cv2
import numpy as np
import pytest
from core.errors import OMRValidationError
from core.input_adapter import prepare_omr_input

TEMPLATE = {"image_width": 120, "image_height": 100}

@pytest.fixture
def gray():
    image = np.full((100, 120), 255, dtype=np.uint8)
    cv2.circle(image, (60, 50), 8, 0, -1)
    return image

@pytest.mark.parametrize("mode", ["gray", "bgr"])
@pytest.mark.parametrize("method", ["otsu", "adaptive_gaussian"])
def test_threshold(gray, mode, method):
    image = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR) if mode == "bgr" else gray
    original = image.copy()
    binary = prepare_omr_input(image, mode, TEMPLATE, preprocessing_config={
        "method": method, "block_size": 91, "c_value": 9
    })
    assert binary.shape == (100, 120)
    assert binary.dtype == np.uint8
    assert set(np.unique(binary)) <= {0, 255}
    assert binary[50, 60] == 255 and binary[0, 0] == 0
    assert np.array_equal(image, original)


def test_binary_passthrough(gray):
    binary = 255 - gray
    result = prepare_omr_input(binary, "binary_inv", TEMPLATE)
    assert np.array_equal(binary, result)
    assert not np.shares_memory(binary, result)

@pytest.mark.parametrize("image,mode,template,code", [
    (None, "gray", TEMPLATE, "INVALID_IMAGE"),
    (np.zeros((0, 120), np.uint8), "gray", TEMPLATE, "INVALID_IMAGE"),
    (np.zeros((100, 120), np.float32), "gray", TEMPLATE, "INVALID_IMAGE"),
    (np.zeros((100, 119), np.uint8), "gray", TEMPLATE, "INVALID_IMAGE_SIZE"),
    (np.zeros((120, 100), np.uint8), "gray", TEMPLATE, "INVALID_IMAGE_SIZE"),
    (np.zeros((100, 120), np.uint8), "bgr", TEMPLATE, "INVALID_IMAGE"),
    (np.zeros((100, 120, 3), np.uint8), "gray", TEMPLATE, "INVALID_IMAGE"),
    (np.zeros((100, 120, 4), np.uint8), "bgr", TEMPLATE, "INVALID_IMAGE"),
    (np.full((100, 120), 128, np.uint8), "binary_inv", TEMPLATE, "INVALID_IMAGE"),
    (np.zeros((100, 120), np.uint8), "rgb", TEMPLATE, "INVALID_IMAGE_MODE"),
    (np.zeros((100, 120), np.uint8), "gray", {}, "INVALID_TEMPLATE"),
    (np.zeros((100, 120), np.uint8), "gray", {"image_width": True, "image_height": 100}, "INVALID_TEMPLATE"),
])
def test_invalid_input(image, mode, template, code):
    with pytest.raises(OMRValidationError) as error:
        prepare_omr_input(image, mode, template)
    assert error.value.code == code

@pytest.mark.parametrize("config", [
    {"method": "unknown"},
    {"method": "adaptive_gaussian", "block_size": 4, "c_value": 9},
    {"method": "adaptive_gaussian", "block_size": 91, "c_value": float("nan")},
])
def test_invalid_config(gray, config):
    with pytest.raises(OMRValidationError) as error:
        prepare_omr_input(gray, "gray", TEMPLATE, preprocessing_config=config)
    assert error.value.code == "INVALID_CONFIG"
