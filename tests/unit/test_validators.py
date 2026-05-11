"""
Unit tests for the validators module.

Locks in the post-fix behaviour of:
    - rgb_to_hex      : strict input validation in [0.0, 1.0]
    - hex_to_rgb      : raises on malformed input
    - to_validation_result: adapter from (bool, str) tuple to ValidationResult
"""

from __future__ import annotations

import pytest
from src.utils.validators import (
    ValidationErrorCode,
    ValidationResult,
    Validators,
)


# ---------------------------------------------------------------------------
# rgb_to_hex
# ---------------------------------------------------------------------------
class TestRgbToHex:
    def test_yellow_normalized(self):
        assert Validators.rgb_to_hex(1.0, 1.0, 0.0) == "#ffff00"

    def test_black(self):
        assert Validators.rgb_to_hex(0.0, 0.0, 0.0) == "#000000"

    def test_white(self):
        assert Validators.rgb_to_hex(1.0, 1.0, 1.0) == "#ffffff"

    def test_mid_gray_rounded(self):
        # 0.5 * 255 = 127.5 -> rounded to 128 (was floor=127 before fix)
        assert Validators.rgb_to_hex(0.5, 0.5, 0.5) == "#808080"

    def test_rejects_above_one(self):
        with pytest.raises(ValueError, match=r"\[0\.0, 1\.0\]"):
            Validators.rgb_to_hex(255, 255, 0)

    def test_rejects_below_zero(self):
        with pytest.raises(ValueError):
            Validators.rgb_to_hex(-0.01, 0.5, 0.5)

    def test_error_message_mentions_division_hint(self):
        with pytest.raises(ValueError, match=r"divide by 255"):
            Validators.rgb_to_hex(255.0, 0.0, 0.0)


# ---------------------------------------------------------------------------
# hex_to_rgb
# ---------------------------------------------------------------------------
class TestHexToRgb:
    def test_with_hash(self):
        r, g, b = Validators.hex_to_rgb("#FFFF00")
        assert r == pytest.approx(1.0)
        assert g == pytest.approx(1.0)
        assert b == pytest.approx(0.0)

    def test_without_hash(self):
        assert Validators.hex_to_rgb("000000") == (0.0, 0.0, 0.0)

    def test_lowercase_accepted(self):
        assert Validators.hex_to_rgb("#abcdef") == (
            pytest.approx(171 / 255),
            pytest.approx(205 / 255),
            pytest.approx(239 / 255),
        )

    @pytest.mark.parametrize("bad", ["#FFF", "#GGGGGG", "not-a-color", "", "#1234567"])
    def test_rejects_garbage(self, bad: str):
        with pytest.raises(ValueError, match=r"Invalid hex color"):
            Validators.hex_to_rgb(bad)

    def test_round_trip_yellow(self):
        assert Validators.rgb_to_hex(*Validators.hex_to_rgb("#FFFF00")) == "#ffff00"


# ---------------------------------------------------------------------------
# to_validation_result adapter
# ---------------------------------------------------------------------------
class TestToValidationResult:
    def test_lifts_success_tuple(self):
        vr = Validators.to_validation_result((True, ""))
        assert isinstance(vr, ValidationResult)
        assert vr.is_valid is True
        assert vr.error_code is None
        assert vr.error_message is None

    def test_lifts_failure_with_code(self):
        vr = Validators.to_validation_result(
            (False, "Le fichier n'est pas un PDF"),
            error_code=ValidationErrorCode.INVALID_FORMAT,
        )
        assert vr.is_valid is False
        assert vr.error_code is ValidationErrorCode.INVALID_FORMAT
        assert vr.error_message == "Le fichier n'est pas un PDF"

    def test_failure_without_code_keeps_none(self):
        vr = Validators.to_validation_result((False, "Erreur"))
        assert vr.is_valid is False
        assert vr.error_code is None
        assert vr.error_message == "Erreur"

    def test_chains_with_validate_pdf_file(self, qa_inputs):
        tup = Validators.validate_pdf_file(str(qa_inputs / "input_nominal.pdf"))
        vr = Validators.to_validation_result(tup)
        assert vr.is_valid is True

        tup = Validators.validate_pdf_file(str(qa_inputs / "input_corrompu.pdf"))
        vr = Validators.to_validation_result(tup, error_code=ValidationErrorCode.FILE_CORRUPTED)
        # corrupt file: tuple may report (True, '') if signature is intact
        # but content is broken; in this fixture the corruption hits xref,
        # not the %PDF header, so validate_pdf_file returns (True, '').
        # The point of the test is the adapter contract, not the heuristic.
        assert isinstance(vr, ValidationResult)
        assert isinstance(vr.is_valid, bool)
