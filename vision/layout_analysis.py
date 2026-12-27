"""Document Layout and Structural Geometry Analysis Module.

Examines document aspect ratio (ISO ID-1 standard ~1.586), text block alignment,
photo zone boundaries, and margin distributions.
"""
import cv2
import numpy as np
from typing import Dict, Any, Union

# ISO/IEC 7810 ID-1 standard aspect ratio: 85.60mm / 53.98mm ~= 1.5858
STANDARD_ID1_ASPECT_RATIO = 1.586
ASPECT_RATIO_TOLERANCE = 0.18

def analyze_document_layout(
    image_input: Union[str, np.ndarray],
    expected_doc_type: str = "AUTO"
) -> Dict[str, Any]:
    """Inspect spatial geometry, aspect ratio, and structural component layout.

    Args:
        image_input: File path or OpenCV BGR numpy array.
        expected_doc_type: Expected document type ('PAN', 'Aadhaar', or 'AUTO').

    Returns:
        Dict with layout conformity metrics, structural flags, and consistency score.
    """
    if isinstance(image_input, str):
        img = cv2.imread(image_input)
        if img is None:
            return {'status': 'error', 'layout_score': 0.0, 'message': 'Image load failed'}
    else:
        img = image_input

    height, width = img.shape[:2]
    aspect_ratio = width / max(1, height)

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    diagnostics = []

    # 1. Aspect Ratio Conformity
    ratio_diff = abs(aspect_ratio - STANDARD_ID1_ASPECT_RATIO)
    is_id_card_ratio = ratio_diff <= ASPECT_RATIO_TOLERANCE

    if is_id_card_ratio:
        diagnostics.append(f"Aspect ratio ({aspect_ratio:.2f}) conforms to standard ID-1 card dimensions.")
        ratio_score = 100.0 - (ratio_diff / ASPECT_RATIO_TOLERANCE) * 20.0
    else:
        diagnostics.append(f"Aspect ratio ({aspect_ratio:.2f}) diverges from standard ID-1 card format (expected ~1.59).")
        ratio_score = max(20.0, 100.0 - (ratio_diff * 60.0))

    # 2. Text Block Segmentation using Morphological Operations
    # Use horizontal rectangular kernel to bridge letter spaces into text lines
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (15, 3))
    grad = cv2.morphologyEx(gray, cv2.MORPH_GRADIENT, kernel)
    _, thresh = cv2.threshold(grad, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
    
    # Connect horizontally adjacent components
    connected = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
    contours, _ = cv2.findContours(connected, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    text_blocks = []
    min_block_area = (width * height) * 0.001 # at least 0.1% area
    max_block_area = (width * height) * 0.40

    for cnt in contours:
        area = cv2.contourArea(cnt)
        if min_block_area < area < max_block_area:
            x, y, w, h = cv2.boundingRect(cnt)
            # Text lines are typically wider than they are tall
            if w > h:
                text_blocks.append({'x': x, 'y': y, 'w': w, 'h': h})

    # 3. Detect candidate Photo region (typically aspect ratio 1.1 - 1.4, occupying 5% - 25% area)
    photo_candidates = []
    # Photo regions usually have lower edge density than text and distinct color variance
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if (width * height * 0.04) < area < (width * height * 0.25):
            x, y, w, h = cv2.boundingRect(cnt)
            block_ratio = h / max(1, w)
            if 1.0 <= block_ratio <= 1.6:
                photo_candidates.append({'x': x, 'y': y, 'w': w, 'h': h, 'area': area})

    has_photo_zone = len(photo_candidates) > 0
    if has_photo_zone:
        diagnostics.append("Candidate photograph zone identified in structural layout.")
    else:
        diagnostics.append("Dedicated photograph zone not definitively isolated.")

    # 4. Margin Evaluation
    if text_blocks:
        min_x = min(b['x'] for b in text_blocks)
        max_x = max(b['x'] + b['w'] for b in text_blocks)
        left_margin = min_x / width
        right_margin = (width - max_x) / width
        has_healthy_margins = (0.02 <= left_margin <= 0.30) and (0.02 <= right_margin <= 0.30)
    else:
        has_healthy_margins = False

    # Layout Consistency Score (0 - 100)
    block_score = min(30.0, len(text_blocks) * 4.0)
    photo_score = 25.0 if has_photo_zone else 10.0
    margin_score = 15.0 if has_healthy_margins else 5.0
    ratio_component = (ratio_score / 100.0) * 30.0

    layout_score = min(100.0, ratio_component + block_score + photo_score + margin_score)

    return {
        'status': 'success',
        'aspect_ratio': round(aspect_ratio, 3),
        'is_standard_id_ratio': is_id_card_ratio,
        'detected_text_blocks': len(text_blocks),
        'photo_zone_detected': has_photo_zone,
        'healthy_margins': has_healthy_margins,
        'layout_score': round(layout_score, 1),
        'diagnostics': diagnostics
    }
