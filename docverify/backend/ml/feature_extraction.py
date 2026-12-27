"""Feature extraction module for document classification and field parsing.

Extracts the exact numeric feature vector required for ML classification:
1. Keyword-match binary features:
   - 'income tax department'
   - 'permanent account number'
   - 'government of india'
   - 'unique identification authority'
   - 'driving licence' / 'driving license'
   - 'passport'
2. Regex-match binary features:
   - Aadhaar pattern: \\d{4}\\s?\\d{4}\\s?\\d{4}
   - PAN pattern: [A-Z]{5}[0-9]{4}[A-Z]
   - Passport pattern: [A-PR-WY][0-9]{7}
   - Driving license pattern: [A-Z]{2}[0-9]{2}\\s?[0-9]{11}
3. Image aspect ratio (width / height)
4. Text density (character count / total pixels)
"""
import re
from typing import List, Dict, Any, Tuple, Optional
import numpy as np

FEATURE_NAMES = [
    "kw_income_tax_department",
    "kw_permanent_account_number",
    "kw_government_of_india",
    "kw_unique_identification_authority",
    "kw_driving_licence",
    "kw_passport",
    "regex_aadhaar",
    "regex_pan",
    "regex_passport",
    "regex_driving_license",
    "aspect_ratio",
    "text_density"
]

KEYWORDS = [
    ("kw_income_tax_department", ["income tax department", "income tax"]),
    ("kw_permanent_account_number", ["permanent account number", "pan card"]),
    ("kw_government_of_india", ["government of india", "govt of india", "bharat sarkar"]),
    ("kw_unique_identification_authority", ["unique identification authority", "uidai", "aadhaar", "aadhar"]),
    ("kw_driving_licence", ["driving licence", "driving license", "union of india driving", "motor vehicles"]),
    ("kw_passport", ["passport", "republic of india passport", "passports"])
]

REGEX_PATTERNS = [
    ("regex_aadhaar", r'\b[2-9]\d{3}\s?\d{4}\s?\d{4}\b'),
    ("regex_pan", r'\b[A-Z]{5}[0-9]{4}[A-Z]{1}\b'),
    ("regex_passport", r'\b[A-PR-WY][0-9]{7}\b'),
    ("regex_driving_license", r'\b[A-Z]{2}[0-9]{2}[-\s]?[0-9]{11}\b')
]


def extract_features_from_text_and_meta(text: str, metadata: dict) -> np.ndarray:
    """Extract a 12-dimensional numeric feature vector from OCR text and image metrics.

    Args:
        text: Raw or clean OCR text string.
        metadata: Dictionary containing 'aspect_ratio', 'text_density', 'width', 'height'.

    Returns:
        1D numpy array with 12 float features.
    """
    clean_text = (text or "").lower()
    features = []

    # 1. Keyword binary matches
    for feat_name, kw_list in KEYWORDS:
        matched = 1.0 if any(kw in clean_text for kw in kw_list) else 0.0
        features.append(matched)

    # 2. Regex binary matches (search uppercase text for strict character codes)
    upper_text = (text or "").upper()
    for feat_name, pattern in REGEX_PATTERNS:
        matched = 1.0 if re.search(pattern, upper_text) else 0.0
        features.append(matched)

    # 3. Aspect ratio
    aspect_ratio = float(metadata.get("aspect_ratio", 1.58))
    features.append(aspect_ratio)

    # 4. Text density (characters per pixel * 1000 for numeric stability)
    text_density = float(metadata.get("text_density", 0.0))
    features.append(text_density * 1000.0)

    return np.array(features, dtype=np.float32)


def extract_fields(document_type: str, raw_text: str) -> Dict[str, Optional[str]]:
    """Extract candidate id_number, name, and dob from OCR text.

    Args:
        document_type: 'Aadhaar', 'PAN', 'Passport', 'Driving License', or 'Unknown'.
        raw_text: OCR text.

    Returns:
        Dict containing {"id_number": ..., "name": ..., "dob": ...}
    """
    text = raw_text or ""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    upper_text = text.upper()

    id_number = None
    name = None
    dob = None

    # Date of birth regex
    dob_match = re.search(r'\b(\d{2}[/-]\d{2}[/-]\d{4})\b', text)
    if dob_match:
        dob = dob_match.group(1).replace('-', '/')
    else:
        yob_match = re.search(r'(?:DOB|Birth|YOB)[\s:]*([12]\d{3})', text, re.IGNORECASE)
        if yob_match:
            dob = f"01/01/{yob_match.group(1)}"

    # Document-specific ID extraction
    doc_type_lower = (document_type or "").lower()

    if doc_type_lower == "aadhaar":
        # Aadhaar: 12 digits, usually 4-4-4
        m = re.search(r'\b([2-9]\d{3}\s?\d{4}\s?\d{4})\b', upper_text)
        if m:
            id_number = m.group(1)
        else:
            m2 = re.search(r'\b(\d{12})\b', upper_text)
            if m2:
                raw_digits = m2.group(1)
                id_number = f"{raw_digits[:4]} {raw_digits[4:8]} {raw_digits[8:]}"

    elif doc_type_lower == "pan":
        m = re.search(r'\b([A-Z]{5}[0-9]{4}[A-Z]{1})\b', upper_text)
        if m:
            id_number = m.group(1)

    elif doc_type_lower == "passport":
        m = re.search(r'\b([A-PR-WY][0-9]{7})\b', upper_text)
        if m:
            id_number = m.group(1)

    elif "driving" in doc_type_lower or doc_type_lower == "dl":
        m = re.search(r'\b([A-Z]{2}[0-9]{2}[-\s]?[0-9]{11})\b', upper_text)
        if m:
            id_number = m.group(1)

    # Name extraction heuristic
    header_stopwords = {
        "GOVERNMENT", "INDIA", "INCOME", "TAX", "DEPARTMENT", "PERMANENT",
        "ACCOUNT", "NUMBER", "REPUBLIC", "PASSPORT", "DRIVING", "LICENCE",
        "LICENSE", "UNION", "MOTOR", "VEHICLES", "AUTHORITY", "AADHAAR",
        "DOB", "DATE", "BIRTH", "MALE", "FEMALE", "SIGNATURE", "FATHER"
    }

    candidate_names = []
    for line in lines:
        cleaned = re.sub(r'[^A-Za-z\s]', '', line).strip()
        words = cleaned.split()
        if 2 <= len(words) <= 4:
            if not any(w.upper() in header_stopwords for w in words):
                candidate_names.append(cleaned.title())

    if candidate_names:
        name = candidate_names[0]

    return {
        "id_number": id_number,
        "name": name,
        "dob": dob
    }
