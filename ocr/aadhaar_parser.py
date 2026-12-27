"""Aadhaar Document Text and Format Parsing Module.

Implements regex pattern matching, the Verhoeff checksum algorithm for official
format verification, and field extraction (Name, DOB, Gender, Address).
"""
import re
import hashlib
from typing import Dict, Any, Optional

# Verhoeff algorithm multiplication table d(j,k)
VERHOEFF_D = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
    [1, 2, 3, 4, 0, 6, 7, 8, 9, 5],
    [2, 3, 4, 0, 1, 7, 8, 9, 5, 6],
    [3, 4, 0, 1, 2, 8, 9, 5, 6, 7],
    [4, 0, 1, 2, 3, 9, 5, 6, 7, 8],
    [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
    [6, 5, 9, 8, 7, 1, 0, 4, 3, 2],
    [7, 6, 5, 9, 8, 2, 1, 0, 4, 3],
    [8, 7, 6, 5, 9, 3, 2, 1, 0, 4],
    [9, 8, 7, 6, 5, 4, 3, 2, 1, 0]
]

# Verhoeff permutation table p(pos, num)
VERHOEFF_P = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
    [1, 5, 7, 6, 2, 8, 3, 0, 9, 4],
    [5, 8, 0, 3, 7, 9, 6, 1, 4, 2],
    [8, 9, 1, 6, 0, 4, 3, 5, 2, 7],
    [9, 4, 5, 3, 1, 2, 6, 8, 7, 0],
    [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
    [2, 7, 9, 3, 8, 0, 6, 4, 1, 5],
    [7, 0, 4, 6, 9, 1, 3, 2, 5, 8]
]

# Verhoeff inverse table inv(j)
VERHOEFF_INV = [0, 4, 3, 2, 1, 5, 6, 7, 8, 9]

def validate_verhoeff(num_str: str) -> bool:
    """Validate 12-digit number using the official Verhoeff checksum algorithm.

    Args:
        num_str: String representation of numbers.

    Returns:
        True if checksum digit is mathematically valid, False otherwise.
    """
    clean_num = re.sub(r'\D', '', num_str)
    if len(clean_num) != 12:
        return False

    c = 0
    # Process from right to left (index 0 is check digit at the far right)
    for i, digit in enumerate(reversed(clean_num)):
        val = int(digit)
        c = VERHOEFF_D[c][VERHOEFF_P[i % 8][val]]

    return c == 0

def mask_aadhaar(number: str) -> str:
    """Safely mask 12-digit Aadhaar number as XXXX XXXX 1234."""
    clean = re.sub(r'\D', '', number)
    if len(clean) == 12:
        return f"XXXX XXXX {clean[-4:]}"
    elif len(clean) > 4:
        return f"XXXX XXXX {clean[-4:]}"
    return "XXXX XXXX XXXX"

def parse_aadhaar_document(raw_text: str) -> Dict[str, Any]:
    """Extract and validate fields from OCR text of an Aadhaar document.

    Args:
        raw_text: Extracted text string from OCR.

    Returns:
        Dict with extracted and masked fields, format validity, and diagnostics.
    """
    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
    full_text = " ".join(lines)

    # 1. Identifier Extraction (12 digits, often formatted as 4-4-4)
    aadhaar_match = re.search(r'\b[2-9]\d{3}\s?\d{4}\s?\d{4}\b', full_text)
    raw_identifier = None
    is_format_valid = False
    verhoeff_valid = False

    if aadhaar_match:
        raw_identifier = re.sub(r'\s', '', aadhaar_match.group(0))
        # Format check: 12 digits starting with 2-9
        if len(raw_identifier) == 12 and raw_identifier[0] not in ('0', '1'):
            is_format_valid = True
            verhoeff_valid = validate_verhoeff(raw_identifier)
    else:
        # Fallback search for any 12 digits
        loose_match = re.search(r'\b\d{12}\b', full_text)
        if loose_match:
            raw_identifier = loose_match.group(0)
            is_format_valid = True
            verhoeff_valid = validate_verhoeff(raw_identifier)

    # 2. Date of Birth / Year of Birth
    dob = None
    dob_match = re.search(r'\b(\d{2}[/-]\d{2}[/-]\d{4})\b', full_text)
    if dob_match:
        dob = dob_match.group(1)
    else:
        yob_match = re.search(r'(?:Year of Birth|YOB|DOB)[\s:]*([12]\d{3})', full_text, re.IGNORECASE)
        if yob_match:
            dob = f"01/01/{yob_match.group(1)}"

    # 3. Gender
    gender = None
    gender_match = re.search(r'\b(MALE|FEMALE|TRANSGENDER)\b', full_text, re.IGNORECASE)
    if gender_match:
        gender = gender_match.group(1).capitalize()

    # 4. Name extraction heuristic
    name = None
    stop_words = {'GOVERNMENT', 'INDIA', 'AADHAAR', 'UNIQUE', 'IDENTIFICATION', 'AUTHORITY',
                  'ENROLMENT', 'HELP', 'MALE', 'FEMALE', 'DOB', 'YEAR', 'BIRTH', 'ADDRESS'}

    for line in lines:
        cleaned = re.sub(r'[^A-Za-z\s]', '', line).strip()
        words = cleaned.split()
        if 2 <= len(words) <= 4:
            # Check if words are valid names and not header stop words
            if not any(w.upper() in stop_words for w in words):
                name = cleaned.title()
                break

    # 5. PIN Code / Address heuristic
    pincode = None
    pin_match = re.search(r'\b([1-9]\d{5})\b', full_text)
    if pin_match:
        pincode = pin_match.group(1)

    # SHA-256 hash for secure duplicate detection
    id_hash = hashlib.sha256(raw_identifier.encode()).hexdigest() if raw_identifier else None

    # Quality and format score
    score = 0.0
    if is_format_valid:
        score += 40.0
    if verhoeff_valid:
        score += 30.0
    if dob:
        score += 15.0
    if name:
        score += 10.0
    if gender:
        score += 5.0

    return {
        'document_type': 'Aadhaar',
        'identifier_found': raw_identifier is not None,
        'identifier_raw': raw_identifier,
        'masked_identifier': mask_aadhaar(raw_identifier) if raw_identifier else 'NOT_FOUND',
        'identifier_hash': id_hash,
        'is_format_valid': is_format_valid,
        'verhoeff_checksum_valid': verhoeff_valid,
        'name': name or 'NOT_DETECTED',
        'dob': dob or 'NOT_DETECTED',
        'gender': gender or 'NOT_DETECTED',
        'pincode': pincode or 'NOT_DETECTED',
        'format_score': score,
        'disclaimer': 'FORMAT VALIDATION ONLY - Not an official UIDAI verification.'
    }
