"""Identity Cross-Validation and Demographic Alignment Module.

Implements fuzzy string comparison, date of birth normalization, and demographic
cross-referencing between OCR extraction and verification records.
"""
from difflib import SequenceMatcher
from typing import Dict, Any, Optional

def compute_string_similarity(str1: str, str2: str) -> float:
    """Calculate normalized Levenshtein-like similarity ratio (0.0 to 1.0)."""
    if not str1 or not str2:
        return 0.0
    s1 = " ".join(str1.strip().upper().split())
    s2 = " ".join(str2.strip().upper().split())
    return SequenceMatcher(None, s1, s2).ratio()

def normalize_date(date_str: Optional[str]) -> Optional[str]:
    """Normalize common date formats (DD/MM/YYYY, DD-MM-YYYY, YYYY-MM-DD) to DD/MM/YYYY."""
    if not date_str or date_str == 'NOT_DETECTED':
        return None
    cleaned = date_str.strip().replace('-', '/')
    parts = cleaned.split('/')
    if len(parts) == 3:
        # Check if year is first (YYYY/MM/DD)
        if len(parts[0]) == 4:
            return f"{parts[2].zfill(2)}/{parts[1].zfill(2)}/{parts[0]}"
        return f"{parts[0].zfill(2)}/{parts[1].zfill(2)}/{parts[2]}"
    return cleaned

def cross_validate_identity(
    ocr_data: Dict[str, Any],
    registry_record: Optional[Dict[str, Any]]
) -> Dict[str, Any]:
    """Compare OCR-extracted demographic data against mock or authorized database record.

    Args:
        ocr_data: Dict containing parsed document fields ('name', 'dob', 'identifier_raw').
        registry_record: Dict containing verified government/mock record fields.

    Returns:
        Dict with match outcome, similarity scores, and verification status.
    """
    if not registry_record:
        return {
            'status': 'RECORD_NOT_FOUND',
            'is_matched': False,
            'name_match': False,
            'dob_match': False,
            'confidence': 0.0,
            'message': 'No matching identifier found in verification registry.'
        }

    ocr_name = ocr_data.get('name', '')
    reg_name = registry_record.get('name', '')
    name_similarity = compute_string_similarity(ocr_name, reg_name)
    name_match = name_similarity >= 0.70 # Tolerance for minor OCR misreads

    ocr_dob = normalize_date(ocr_data.get('dob'))
    reg_dob = normalize_date(registry_record.get('dob'))
    dob_match = (ocr_dob == reg_dob) if (ocr_dob and reg_dob) else False

    record_status = registry_record.get('status', 'ACTIVE')

    # Overall cross-check scoring
    if name_match and dob_match and 'ACTIVE' in record_status:
        match_status = 'FULL_MATCH'
        confidence = 100.0
        msg = f"Demographics and identifier fully validated against registry ({record_status})."
    elif name_match and 'ACTIVE' in record_status:
        match_status = 'NAME_MATCH_PARTIAL'
        confidence = 80.0
        msg = "Name and identifier matched; Date of Birth could not be strictly cross-verified."
    elif 'SUSPENDED' in record_status or 'INVALID' in record_status:
        match_status = 'RECORD_STATUS_ALERT'
        confidence = 30.0
        msg = f"Identifier found in registry but flagged with status: {record_status}."
    else:
        match_status = 'DATA_MISMATCH'
        confidence = 20.0
        msg = f"Extracted visual name ('{ocr_name}') diverges from registered name ('{reg_name}')."

    return {
        'status': match_status,
        'is_matched': name_match,
        'name_similarity': round(name_similarity * 100.0, 1),
        'name_match': name_match,
        'dob_match': dob_match,
        'record_status': record_status,
        'confidence': confidence,
        'message': msg,
        'registered_name_preview': f"{reg_name[:3]}... {reg_name.split()[-1] if len(reg_name.split()) > 1 else ''}"
    }
