"""Field validation rules for identity documents.

All validation functions return a structured dictionary:
{"valid_format": bool, "reason": str}
"""
import re
from typing import Dict, Any, Optional

PAN_ENTITY_CODES = {'P', 'C', 'H', 'A', 'B', 'G', 'J', 'L', 'F', 'T'}
PAN_ENTITY_LABELS = {
    'P': 'Individual',
    'C': 'Company',
    'H': 'Hindu Undivided Family (HUF)',
    'A': 'Association of Persons (AOP)',
    'B': 'Body of Individuals (BOI)',
    'G': 'Government Agency',
    'J': 'Artificial Juridical Person',
    'L': 'Local Authority',
    'F': 'Firm / LLP',
    'T': 'Trust'
}


def validate_aadhaar(id_str: Optional[str]) -> Dict[str, Any]:
    """Validate 12-digit Aadhaar number format.

    Rules:
    - Exactly 12 digits (optionally space-separated as 4-4-4).
    - Cannot have all 12 identical digits (e.g. 0000 0000 0000 or 1111 1111 1111).
    """
    if not id_str or not isinstance(id_str, str):
        return {"valid_format": False, "reason": "No Aadhaar number provided for validation"}

    clean = id_str.strip()
    match = re.match(r'^\d{4}\s?\d{4}\s?\d{4}$', clean)
    if not match:
        return {
            "valid_format": False,
            "reason": "Invalid Aadhaar format: Must be 12 digits (optionally space-separated 4-4-4)"
        }

    digits_only = re.sub(r'\s', '', clean)
    if len(set(digits_only)) == 1:
        return {
            "valid_format": False,
            "reason": "Invalid Aadhaar number: All 12 digits cannot be identical"
        }

    return {
        "valid_format": True,
        "reason": "Matches standard 12-digit Aadhaar format"
    }


def validate_pan(id_str: Optional[str]) -> Dict[str, Any]:
    """Validate 10-character Indian Permanent Account Number (PAN).

    Rules:
    - Exactly 10 chars: 5 uppercase letters, 4 digits, 1 uppercase letter (^[A-Z]{5}[0-9]{4}[A-Z]{1}$).
    - The 4th character denotes the entity type code ({P, C, H, A, B, G, J, L, F, T}).
      If the 4th character is not one of these, return valid_format: True with reason flagging it
      as 'format suspicious' rather than hard-failing.
    """
    if not id_str or not isinstance(id_str, str):
        return {"valid_format": False, "reason": "No PAN provided for validation"}

    clean = id_str.strip().upper()
    if not re.match(r'^[A-Z]{5}[0-9]{4}[A-Z]{1}$', clean):
        return {
            "valid_format": False,
            "reason": "Invalid PAN format: Must be 5 uppercase letters, 4 digits, and 1 letter (e.g., ABCDE1234F)"
        }

    entity_code = clean[3]
    if entity_code in PAN_ENTITY_CODES:
        entity_name = PAN_ENTITY_LABELS.get(entity_code, entity_code)
        return {
            "valid_format": True,
            "reason": f"Matches standard PAN format ({entity_name} - code '{entity_code}')"
        }
    else:
        return {
            "valid_format": True,
            "reason": f"Format suspicious: 4th character '{entity_code}' is not a recognized entity type code ({', '.join(sorted(PAN_ENTITY_CODES))})"
        }


def validate_passport(id_str: Optional[str]) -> Dict[str, Any]:
    """Validate standard Indian Passport number format.

    Rules:
    - 1 letter (excluding Q, X, Z per standard passport issuance: A-PR-WY) followed by 7 digits.
    - Matches ^[A-PR-WY][0-9]{7}$
    """
    if not id_str or not isinstance(id_str, str):
        return {"valid_format": False, "reason": "No Passport number provided for validation"}

    clean = id_str.strip().upper()
    if not re.match(r'^[A-PR-WY][0-9]{7}$', clean):
        return {
            "valid_format": False,
            "reason": "Invalid Passport format: Must be 1 letter ([A-PR-WY]) followed by 7 digits (e.g., K1234567)"
        }

    return {
        "valid_format": True,
        "reason": "Matches standard Indian Passport format"
    }


def validate_driving_license(id_str: Optional[str]) -> Dict[str, Any]:
    """Validate standard Indian Driving License (DL) number format.

    Rules:
    - 2-letter state code + 2-digit RTO code + optional space/hyphen + 11-digit serial number.
    - Example: DL01 20110012345 or MH1220190012345.
    """
    if not id_str or not isinstance(id_str, str):
        return {"valid_format": False, "reason": "No Driving License number provided for validation"}

    clean = id_str.strip().upper()
    if not re.match(r'^[A-Z]{2}[0-9]{2}[-\s]?[0-9]{11}$', clean):
        return {
            "valid_format": False,
            "reason": "Invalid Driving License format: Expected 2-letter state code + 2-digit RTO + 11-digit number"
        }

    return {
        "valid_format": True,
        "reason": "Matches standard Indian Driving License format"
    }


def validate_document_fields(document_type: str, id_number: Optional[str]) -> Dict[str, Any]:
    """Dispatcher to validate fields based on detected document type."""
    normalized_type = (document_type or '').strip().lower()

    if normalized_type == 'aadhaar':
        return validate_aadhaar(id_number)
    elif normalized_type == 'pan':
        return validate_pan(id_number)
    elif normalized_type == 'passport':
        return validate_passport(id_number)
    elif normalized_type in ('driving license', 'driving licence', 'dl'):
        return validate_driving_license(id_number)
    elif normalized_type == 'unknown':
        return {
            "valid_format": False,
            "reason": "Document type could not be identified with sufficient confidence"
        }
    else:
        return {
            "valid_format": False,
            "reason": f"Unsupported or unrecognized document type '{document_type}'"
        }
