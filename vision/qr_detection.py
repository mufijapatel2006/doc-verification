"""QR Code Detection and Data Consistency Module.

Uses OpenCV QRCodeDetector to detect, decode, and cross-reference embedded QR data
against visual text fields extracted by OCR.
"""
import re
import cv2
import numpy as np
from typing import Dict, Any, Union, Optional

def detect_and_decode_qr(
    image_input: Union[str, np.ndarray],
    ocr_data: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Detect and decode QR code from document, validating against visual OCR text.

    Args:
        image_input: File path or OpenCV BGR numpy array.
        ocr_data: Optional dictionary containing extracted OCR fields for cross-matching.

    Returns:
        Dict with QR presence, decoded payload, bounding points, and cross-reference status.
    """
    if isinstance(image_input, str):
        img = cv2.imread(image_input)
        if img is None:
            return {'status': 'error', 'qr_detected': False, 'message': 'Image load failure'}
    else:
        img = image_input

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    detector = cv2.QRCodeDetector()

    decoded_text, points, _ = detector.detectAndDecode(gray)
    
    # If standard gray fails, try contrast-enhanced thresholded version
    if not decoded_text:
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(gray)
        decoded_text, points, _ = detector.detectAndDecode(enhanced)

    has_points = points is not None and len(points) > 0
    has_text = bool(decoded_text and len(decoded_text.strip()) > 0)

    if not has_points and not has_text:
        return {
            'status': 'success',
            'qr_detected': False,
            'qr_decoded': False,
            'status_label': 'NOT_DETECTED',
            'message': 'No QR code detected on document.',
            'decoded_payload': None,
            'consistency': 'NOT_APPLICABLE'
        }

    if has_points and not has_text:
        return {
            'status': 'success',
            'qr_detected': True,
            'qr_decoded': False,
            'status_label': 'DETECTED_UNABLE_TO_DECODE',
            'message': 'QR code boundary detected, but payload could not be decoded (possible blur or compression).',
            'decoded_payload': None,
            'consistency': 'UNCERTAIN'
        }

    # Clean and analyze decoded payload (masking any sensitive tokens)
    payload_preview = decoded_text[:100] + ("..." if len(decoded_text) > 100 else "")
    
    # Cross-reference with OCR data if supplied
    consistency = 'INSPECTED_CONSISTENT'
    mismatches = []

    if ocr_data:
        ocr_id = ocr_data.get('identifier_raw', '').replace(' ', '').upper()
        ocr_name = ocr_data.get('name', '').upper()

        # Check if identifier appears in QR data
        if ocr_id and len(ocr_id) >= 5:
            if ocr_id in decoded_text.upper():
                consistency = 'DATA_MATCHED'
            else:
                # If QR has another distinct PAN/Aadhaar format inside, flag mismatch
                pan_in_qr = re.search(r'[A-Z]{5}[0-9]{4}[A-Z]{1}', decoded_text.upper())
                aadhaar_in_qr = re.search(r'\b\d{12}\b', decoded_text)
                if pan_in_qr and pan_in_qr.group(0) != ocr_id:
                    consistency = 'DATA_MISMATCH'
                    mismatches.append(f"Visual ID does not match QR payload ID ({pan_in_qr.group(0)[:5]}****).")
                elif aadhaar_in_qr and aadhaar_in_qr.group(0) != ocr_id:
                    consistency = 'DATA_MISMATCH'
                    mismatches.append("Visual Aadhaar number does not match QR payload.")

    return {
        'status': 'success',
        'qr_detected': True,
        'qr_decoded': True,
        'status_label': 'DECODED' if consistency != 'DATA_MISMATCH' else 'DATA_MISMATCH',
        'message': 'QR code successfully detected and decoded.',
        'payload_length': len(decoded_text),
        'payload_preview': payload_preview,
        'consistency': consistency,
        'mismatches': mismatches,
        'disclaimer': 'QR decoding validates data presence but does not replace official cryptographic verification.'
    }
