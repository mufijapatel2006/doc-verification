"""Image Quality Assessment Module.

Evaluates resolution, sharpness, illumination, contrast, and glare
to ensure the document meets standards for reliable OCR and forensic analysis.
"""
import cv2
import numpy as np
from typing import Dict, Any, Union

def assess_image_quality(image_input: Union[str, np.ndarray]) -> Dict[str, Any]:
    """Assess overall physical and visual quality of a document image.

    Args:
        image_input: File path to image or existing OpenCV BGR numpy array.

    Returns:
        Dict containing quality metrics, overall assessment, and diagnostic flags.
    """
    if isinstance(image_input, str):
        img = cv2.imread(image_input)
        if img is None:
            return {
                'status': 'error',
                'message': 'Failed to load image file',
                'quality_score': 0.0,
                'assessment': 'UNUSABLE'
            }
    else:
        img = image_input

    height, width = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # 1. Resolution Check
    total_pixels = width * height
    min_pixels = 300 * 200 # Minimum acceptable thumbnail
    recommended_pixels = 800 * 500

    resolution_ok = total_pixels >= recommended_pixels
    is_low_res = total_pixels < min_pixels

    # 2. Blur / Sharpness using Laplacian Variance
    laplacian = cv2.Laplacian(gray, cv2.CV_64F)
    sharpness_score = float(laplacian.var())
    is_blurry = sharpness_score < 80.0

    # 3. Brightness and Glare using Luminance Channel
    mean_brightness = float(np.mean(gray))
    std_contrast = float(np.std(gray))

    is_dark = mean_brightness < 45.0
    is_overexposed = mean_brightness > 230.0

    # Detect localized glare / specular highlight regions
    glare_mask = cv2.threshold(gray, 248, 255, cv2.THRESH_BINARY)[1]
    glare_ratio = float(np.sum(glare_mask > 0) / total_pixels)
    has_glare = glare_ratio > 0.08 # More than 8% pure white specular reflection

    # 4. Diagnostics compilation
    diagnostics = []
    penalty = 0.0

    if is_low_res:
        diagnostics.append("Resolution is very low; OCR accuracy may be significantly degraded.")
        penalty += 40.0
    elif not resolution_ok:
        diagnostics.append("Moderate resolution; higher resolution is recommended.")
        penalty += 15.0

    if is_blurry:
        diagnostics.append(f"Image appears blurry (sharpness score: {sharpness_score:.1f}).")
        penalty += 30.0

    if is_dark:
        diagnostics.append("Document image is underexposed/dark.")
        penalty += 20.0
    elif is_overexposed:
        diagnostics.append("Document image is heavily overexposed.")
        penalty += 20.0

    if has_glare:
        diagnostics.append(f"Specular reflection/glare detected over {glare_ratio*100:.1f}% of document surface.")
        penalty += 25.0

    if not diagnostics:
        diagnostics.append("Image resolution, contrast, and focus are optimal for verification.")

    quality_score = max(0.0, min(100.0, 100.0 - penalty))

    if quality_score >= 80.0:
        assessment = 'EXCELLENT'
    elif quality_score >= 55.0:
        assessment = 'ACCEPTABLE'
    elif quality_score >= 30.0:
        assessment = 'POOR'
    else:
        assessment = 'UNUSABLE'

    return {
        'status': 'success',
        'width': width,
        'height': height,
        'aspect_ratio': round(width / max(1, height), 3),
        'sharpness_score': round(sharpness_score, 2),
        'brightness': round(mean_brightness, 2),
        'contrast': round(std_contrast, 2),
        'glare_ratio': round(glare_ratio, 4),
        'is_blurry': is_blurry,
        'quality_score': round(quality_score, 1),
        'assessment': assessment,
        'diagnostics': diagnostics
    }
