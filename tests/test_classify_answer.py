import json
from pathlib import Path

import pytest

from core.answer_detection import classify_answer
from core.errors import OMRValidationError

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "configs" / "omr.json").read_text(encoding="utf-8"))["recognition"]


@pytest.mark.parametrize("values,status,answer,marked", [
    ([.03, .87, .04, .05], "VALID", "B", ["B"]),
    ([.02, .03, .02, .04], "BLANK", None, []),
    ([.85, .03, .81, .04], "MULTIPLE", None, ["A", "C"]),
    ([.04, .23, .05, .03], "UNCERTAIN", None, []),
    ([.03, .85, .25, .04], "UNCERTAIN", None, ["B"]),
    ([.10, .01, .01, .01], "UNCERTAIN", None, []),
    ([.30, .01, .01, .01], "VALID", "A", ["A"]),
    ([.30, .30, .01, .01], "MULTIPLE", None, ["A", "B"]),
    ([.90, .10, .01, .01], "UNCERTAIN", None, ["A"]),
    ([.01, .02, .03, 1.0], "VALID", "D", ["D"]),
])
def test_decision(values, status, answer, marked):
    ratios = dict(zip("ABCD", values))
    result = classify_answer(1, ratios, CONFIG)
    assert result["status"] == status
    assert result["answer"] == answer
    assert result["marked_choices"] == marked
    assert result["needs_review"] == (status == "UNCERTAIN")
    assert result["fill_ratios"] == ratios
    assert result["margin"] == pytest.approx(sorted(values)[-1] - sorted(values)[-2])


def test_margin_stricter_config():
    cfg = dict(CONFIG, min_margin=.5)
    assert classify_answer(1, dict(A=.4, B=.05, C=.03, D=.02), cfg)["status"] == "UNCERTAIN"


def test_margin_equality():
    cfg = dict(CONFIG, min_margin=.35)
    assert classify_answer(1, dict(A=.4, B=.05, C=.03, D=.02), cfg)["status"] == "VALID"


@pytest.mark.parametrize("ratios", [
    dict(A=.1, B=.2, C=.3),
    dict(A=-.1, B=.2, C=.3, D=.4),
    dict(A=float("nan"), B=.2, C=.3, D=.4),
    dict(A=True, B=.2, C=.3, D=.4),
    dict(A=1.1, B=.2, C=.3, D=.4),
])
def test_invalid_ratios(ratios):
    with pytest.raises(OMRValidationError) as exc:
        classify_answer(1, ratios, CONFIG)
    assert exc.value.code == "INVALID_RECOGNITIONS"


def test_invalid_config():
    with pytest.raises(OMRValidationError) as exc:
        classify_answer(1, dict(A=.1, B=.2, C=.3, D=.4), dict(CONFIG, blank_threshold=.4))
    assert exc.value.code == "INVALID_CONFIG"


def test_invalid_question():
    with pytest.raises(OMRValidationError) as exc:
        classify_answer(0, dict(A=.1, B=.2, C=.3, D=.4), CONFIG)
    assert exc.value.code == "INVALID_RECOGNITIONS"
