"""Feature Extraction Pipeline for ML Document Authenticity Classification.

Computes a comprehensive 12-dimensional numerical feature vector combining
computer vision, ELA, noise analysis, copy-move detection, layout metrics, and OCR confidence.
"""
import os
import cv2
import numpy as np
from typing import Dict, Any, List, Optional, Tuple

from vision.image_quality import assess_image_quality
from vision.ela_analysis import perform_ela_analysis
from vision.noise_analysis import analyze_noise_inconsistency
from vision.edge_analysis import analyze_edge_discontinuities
from vision.tampering_detection import detect_copy_move_forgery
from vision.layout_analysis import analyze_document_layout
from vision.qr_detection import detect_and_decode_qr
from ocr.text_extraction import extract_document_text
from ocr.aadhaar_parser import parse_aadhaar_document
from ocr.pan_parser import parse_pan_document

FEATURE_NAMES = [
    'brightness',
    'contrast',
    'sharpness',
    'edge_density',
    'noise_score',
    'ela_score',
    'compression_score',
    'copy_move_score',
    'ocr_confidence',
    'text_consistency',
    'layout_consistency',
    'qr_status'
]

def compute_dct_compression_score(gray: np.ndarray) -> float:
    """Compute high-frequency DCT energy ratio to quantify compression artifacts."""
    h, w = gray.shape[:2]
    # Crop to multiple of 8
    h_adj = (h // 8) * 8
    w_adj = (w // 8) * 8
    if h_adj < 16 or w_adj < 16:
        return 50.0

    cropped = np.float32(gray[:h_adj, :w_adj])
    dct = cv2.dct(cropped)
    # Energy in bottom-right quadrant (high frequencies)
    high_freq = dct[h_adj // 2:, w_adj // 2:]
    high_energy = float(np.sum(np.abs(high_freq)))
    total_energy = float(np.sum(np.abs(dct))) + 1e-5

    ratio = (high_energy / total_energy) * 100.0
    return min(100.0, ratio * 20.0)

def extract_document_features(
    image_path: str,
    doc_type_hint: str = 'AUTO',
    tesseract_cmd: Optional[str] = None
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Extract 12-dimensional feature vector and comprehensive inspection metadata.

    Args:
        image_path: Path to document image file.
        doc_type_hint: Document type ('PAN', 'Aadhaar', or 'AUTO').
        tesseract_cmd: Optional path to Tesseract OCR binary.

    Returns:
        Tuple of (numpy feature array with shape (12,), dictionary of detailed intermediate results).
    """
    img = cv2.imread(image_path)
    if img is None:
        raise ValueError(f"Failed to load image from: {image_path}")

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # 1. Vision Quality
    quality_res = assess_image_quality(img)
    brightness = quality_res['brightness']
    contrast = quality_res['contrast']
    sharpness = min(1000.0, quality_res['sharpness_score'])

    # 2. Edge Analysis
    edge_res = analyze_edge_discontinuities(img)
    edge_density = edge_res['edge_density']

    # 3. Noise Analysis
    noise_res = analyze_noise_inconsistency(img)
    noise_score = noise_res['noise_score']

    # 4. Error Level Analysis (ELA)
    ela_res = perform_ela_analysis(image_path)
    ela_score = ela_res['ela_score']

    # 5. JPEG DCT Compression Metric
    compression_score = compute_dct_compression_score(gray)

    # 6. Copy-Move Forgery Detection
    copy_move_res = detect_copy_move_forgery(img)
    copy_move_score = copy_move_res['copy_move_score']

    # 7. Layout Analysis
    layout_res = analyze_document_layout(img, expected_doc_type=doc_type_hint)
    layout_consistency = layout_res['layout_score']

    # 8. OCR Text Extraction
    ocr_res = extract_document_text(img, tesseract_cmd=tesseract_cmd)
    ocr_confidence = ocr_res.get('confidence', 0.0)
    raw_text = ocr_res.get('raw_text', '')

    # 9. Format & Field Consistency
    if doc_type_hint.upper() == 'AADHAAR' or ('AADHAAR' in raw_text.upper() or 'UIDAI' in raw_text.upper()):
        parsed = parse_aadhaar_document(raw_text)
    else:
        # Default or PAN
        parsed = parse_pan_document(raw_text)

    text_consistency = parsed.get('format_score', 0.0) / 100.0

    # 10. QR Code Analysis
    qr_res = detect_and_decode_qr(img, ocr_data=parsed)
    if not qr_res['qr_detected']:
        qr_status = 0.0
    elif qr_res['consistency'] == 'DATA_MISMATCH':
        qr_status = -1.0 # Significant red flag
    elif qr_res['qr_decoded']:
        qr_status = 1.0 # Consistent
    else:
        qr_status = 0.5 # Detected but not decoded

    feature_vector = np.array([
        brightness,
        contrast,
        sharpness,
        edge_density,
        noise_score,
        ela_score,
        compression_score,
        copy_move_score,
        ocr_confidence,
        text_consistency,
        layout_consistency,
        qr_status
    ], dtype=np.float32)

    meta_details = {
        'quality': quality_res,
        'edge': edge_res,
        'noise': noise_res,
        'ela': ela_res,
        'copy_move': copy_move_res,
        'layout': layout_res,
        'ocr': ocr_res,
        'parsed_doc': parsed,
        'qr': qr_res,
        'features_dict': dict(zip(FEATURE_NAMES, feature_vector.tolist()))
    }

    return feature_vector, meta_details
