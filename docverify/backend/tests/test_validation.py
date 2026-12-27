"""Unit tests for ID validation rules."""
import pytest
import sys
import os

# Ensure backend root is on sys.path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from validation.field_rules import (
    validate_aadhaar,
    validate_pan,
    validate_passport,
    validate_driving_license,
    validate_document_fields,
    PAN_ENTITY_CODES
)


class TestAadhaarValidation:
    """Tests for 12-digit Aadhaar number rules."""

    def test_valid_aadhaar_plain(self):
        result = validate_aadhaar("987654321098")
        assert result["valid_format"] is True
        assert "Matches standard" in result["reason"]

    def test_valid_aadhaar_space_separated(self):
        result = validate_aadhaar("9123 4567 8901")
        assert result["valid_format"] is True

    def test_invalid_too_short(self):
        result = validate_aadhaar("12345678")
        assert result["valid_format"] is False
        assert "Must be 12 digits" in result["reason"]

    def test_invalid_too_long(self):
        result = validate_aadhaar("1234567890123")
        assert result["valid_format"] is False

    def test_invalid_all_identical_digits(self):
        for digit in ["0000 0000 0000", "111111111111", "999999999999"]:
            result = validate_aadhaar(digit)
            assert result["valid_format"] is False
            assert "cannot be identical" in result["reason"]

    def test_invalid_contains_letters(self):
        result = validate_aadhaar("98765432109A")
        assert result["valid_format"] is False

    def test_empty_or_none(self):
        assert validate_aadhaar("")["valid_format"] is False
        assert validate_aadhaar(None)["valid_format"] is False


class TestPANValidation:
    """Tests for 10-character PAN number rules."""

    def test_valid_individual_pan(self):
        result = validate_pan("ABCPE1234F")
        assert result["valid_format"] is True
        assert "Individual" in result["reason"]

    def test_valid_company_pan(self):
        result = validate_pan("XYZCA9876K")
        assert result["valid_format"] is True
        assert "Company" in result["reason"]

    def test_pan_case_insensitivity(self):
        result = validate_pan("abcpe1234f")
        assert result["valid_format"] is True

    def test_pan_suspicious_entity_code(self):
        # 4th char is 'X' which is not in PAN_ENTITY_CODES
        # Must return valid_format: True, but reason flagged as suspicious
        result = validate_pan("ABCXE1234F")
        assert result["valid_format"] is True
        assert "Format suspicious" in result["reason"]
        assert "'X'" in result["reason"]

    def test_invalid_pan_length(self):
        assert validate_pan("ABCD1234F")["valid_format"] is False
        assert validate_pan("ABCDEF12345F")["valid_format"] is False

    def test_invalid_pan_format(self):
        # Digits in first 5 chars
        assert validate_pan("AB1DE1234F")["valid_format"] is False
        # Letters in middle 4 digits
        assert validate_pan("ABCDE12AF")["valid_format"] is False

    def test_empty_or_none(self):
        assert validate_pan("")["valid_format"] is False
        assert validate_pan(None)["valid_format"] is False


class TestPassportValidation:
    """Tests for 8-character Indian Passport number rules."""

    def test_valid_passport(self):
        result = validate_passport("A1234567")
        assert result["valid_format"] is True

    def test_valid_passport_all_valid_initials(self):
        for letter in ["A", "J", "K", "L", "M", "N", "P", "R", "S", "T", "U", "V", "W", "Y"]:
            res = validate_passport(f"{letter}9876543")
            assert res["valid_format"] is True, f"Failed for initial {letter}"

    def test_disallowed_initial_letters(self):
        # Q, X, Z are not used in standard Indian passport series
        for letter in ["Q", "X", "Z"]:
            res = validate_passport(f"{letter}1234567")
            assert res["valid_format"] is False

    def test_invalid_passport_length(self):
        assert validate_passport("A123456")["valid_format"] is False
        assert validate_passport("A12345678")["valid_format"] is False

    def test_empty_or_none(self):
        assert validate_passport("")["valid_format"] is False
        assert validate_passport(None)["valid_format"] is False


class TestDrivingLicenseValidation:
    """Tests for Indian Driving License number rules."""

    def test_valid_dl_standard(self):
        result = validate_driving_license("DL0120110012345")
        assert result["valid_format"] is True

    def test_valid_dl_with_space(self):
        result = validate_driving_license("MH12 20180012345")
        assert result["valid_format"] is True

    def test_invalid_dl_short(self):
        result = validate_driving_license("DL0112345")
        assert result["valid_format"] is False

    def test_empty_or_none(self):
        assert validate_driving_license("")["valid_format"] is False
        assert validate_driving_license(None)["valid_format"] is False


class TestDispatcher:
    """Tests for validate_document_fields dispatcher."""

    def test_dispatch_aadhaar(self):
        res = validate_document_fields("Aadhaar", "987654321098")
        assert res["valid_format"] is True

    def test_dispatch_pan(self):
        res = validate_document_fields("PAN", "ABCDE1234F")
        assert res["valid_format"] is True

    def test_dispatch_unknown(self):
        res = validate_document_fields("Unknown", "123456")
        assert res["valid_format"] is False
        assert "not be identified" in res["reason"]
