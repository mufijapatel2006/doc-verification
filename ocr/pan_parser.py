"""PAN (Permanent Account Number) Document Text and Format Parsing Module.

Implements regex pattern matching, entity code validation (4th char: P, C, H, etc.),
surname character alignment (5th char), and demographic field extraction.
"""
import re
import hashlib
from typing import Dict, Any, Optional

PAN_ENTITY_TYPES = {
    'P': 'Individual (Person)',
    'C': 'Company',
    'H': 'Hindu Undivided Family (HUF)',
    'F': 'Firm / Limited Liability Partnership',
    'A': 'Association of Persons (AOP)',
    'T': 'Trust',
    'B': 'Body of Individuals (BOI)',
    'L': 'Local Authority',
    'J': 'Artificial Juridical Person',
    'G': 'Government Agency'
}

def mask_pan(pan: str) -> str:
    """Safely mask 10-character PAN as ABCDE****F."""
    clean = re.sub(r'[^A-Za-z0-9]', '', pan).upper()
    if len(clean) == 10:
        return f"{clean[:5]}****{clean[-1]}"
    elif len(clean) >= 5:
        return f"{clean[:5]}****"
    return "ABCDE****F"

def parse_pan_document(raw_text: str) -> Dict[str, Any]:
    """Extract and validate PAN card fields from OCR output.

    Args:
        raw_text: Raw string extracted by OCR.

    Returns:
        Dict with PAN identifier, masked value, entity type, name, father's name, DOB, and score.
    """
    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
    full_text = " ".join(lines)

    # 1. PAN Number Regex: exactly 5 letters, 4 digits, 1 letter
    pan_match = re.search(r'\b([A-Z]{5}[0-9]{4}[A-Z]{1})\b', full_text.upper())
    raw_pan = None
    entity_code = None
    entity_description = None
    is_valid_format = False

    if pan_match:
        raw_pan = pan_match.group(1)
        entity_code = raw_pan[3]
        entity_description = PAN_ENTITY_TYPES.get(entity_code, f'Entity ({entity_code})')
        is_valid_format = True

    # 2. Date of Birth
    dob = None
    dob_match = re.search(r'\b(\d{2}[/-]\d{2}[/-]\d{4})\b', full_text)
    if dob_match:
        dob = dob_match.group(1)

    # 3. Name and Father's Name Heuristic
    # Typical PAN layout has:
    # Line 1: Header (INCOME TAX DEPARTMENT)
    # Line 2: Name
    # Line 3: Father's Name
    # Line 4: Date of Birth
    # Line 5: PAN Number
    name = None
    father_name = None
    candidate_names = []

    header_stop_words = {'INCOME', 'TAX', 'DEPARTMENT', 'GOVT', 'INDIA', 'PERMANENT',
                         'ACCOUNT', 'NUMBER', 'CARD', 'SIGNATURE', 'DATE', 'BIRTH', 'FATHER'}

    for line in lines:
        cleaned = re.sub(r'[^A-Za-z\s]', '', line).strip()
        words = cleaned.split()
        if 2 <= len(words) <= 4:
            if not any(w.upper() in header_stop_words for w in words):
                candidate_names.append(cleaned.title())

    if len(candidate_names) >= 1:
        name = candidate_names[0]
    if len(candidate_names) >= 2:
        father_name = candidate_names[1]

    # Check 5th character rule (should match first letter of surname if individual 'P')
    surname_match = None
    if is_valid_format and raw_pan and entity_code == 'P' and name:
        name_parts = name.split()
        if len(name_parts) >= 2:
            surname_initial = name_parts[-1][0].upper()
            surname_match = (surname_initial == raw_pan[4])

    id_hash = hashlib.sha256(raw_pan.encode()).hexdigest() if raw_pan else None

    # Format score (0 - 100)
    score = 0.0
    if is_valid_format:
        score += 50.0
    if dob:
        score += 20.0
    if name:
        score += 15.0
    if father_name:
        score += 10.0
    if surname_match is True:
        score += 5.0

    return {
        'document_type': 'PAN',
        'identifier_found': raw_pan is not None,
        'identifier_raw': raw_pan,
        'masked_identifier': mask_pan(raw_pan) if raw_pan else 'NOT_FOUND',
        'identifier_hash': id_hash,
        'is_format_valid': is_valid_format,
        'entity_code': entity_code,
        'entity_type': entity_description,
        'surname_rule_matched': surname_match,
        'name': name or 'NOT_DETECTED',
        'father_name': father_name or 'NOT_DETECTED',
        'dob': dob or 'NOT_DETECTED',
        'format_score': score,
        'disclaimer': 'FORMAT VALIDATION ONLY - Not an official Income Tax Department verification.'
    }
