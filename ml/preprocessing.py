"""Document Image Preprocessing Pipeline.

Provides image normalization, noise reduction, CLAHE contrast enhancement,
unsharp masking, deskewing, and perspective correction.
"""
import os
import cv2
import numpy as np
from typing import Tuple, Dict, Any, Optional

def resize_image(image: np.ndarray, target_width: int = 1000) -> np.ndarray:
    """Resize image maintaining aspect ratio."""
    h, w = image.shape[:2]
    if w == 0:
        return image
    ratio = target_width / float(w)
    target_height = int(h * ratio)
    return cv2.resize(image, (target_width, target_height), interpolation=cv2.INTER_AREA)

def deskew_image(gray: np.ndarray) -> Tuple[np.ndarray, float]:
    """Detect and correct slight document skew angle."""
    # Invert image: text becomes white, background black
    thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)[1]
    
    # Find all coordinates of foreground pixels
    coords = np.column_stack(np.where(thresh > 0))
    if coords.shape[0] < 50:
        return gray, 0.0

    # Determine minimum area bounding box
    rect = cv2.minAreaRect(coords)
    angle = rect[-1]

    # OpenCV minAreaRect angle adjustment
    if angle < -45:
        angle = -(90 + angle)
    elif angle > 45:
        angle = 90 - angle
    else:
        angle = -angle

    # Only deskew if angle is meaningful and within reasonable scan range (-15 to 15 deg)
    if abs(angle) > 0.5 and abs(angle) < 20.0:
        h, w = gray.shape[:2]
        center = (w // 2, h // 2)
        M = cv2.getRotationMatrix2D(center, angle, 1.0)
        rotated = cv2.warpAffine(gray, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        return rotated, angle

    return gray, 0.0

def enhance_contrast(gray: np.ndarray) -> np.ndarray:
    """Enhance local document contrast using CLAHE."""
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    return clahe.apply(gray)

def sharpen_image(gray: np.ndarray) -> np.ndarray:
    """Sharpen document text edges using unsharp masking."""
    gaussian = cv2.GaussianBlur(gray, (0, 0), 2.0)
    unsharp = cv2.addWeighted(gray, 1.5, gaussian, -0.5, 0)
    return unsharp

def correct_perspective(image: np.ndarray) -> Tuple[np.ndarray, bool]:
    """Detect outer 4-corner boundary of document card and perform 4-point perspective warp."""
    h, w = image.shape[:2]
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
    
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    edged = cv2.Canny(blurred, 50, 150)

    contours, _ = cv2.findContours(edged, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    contours = sorted(contours, key=cv2.contourArea, reverse=True)[:5]

    doc_cnt = None
    for c in contours:
        peri = cv2.arcLength(c, True)
        approx = cv2.approxPolyDP(c, 0.02 * peri, True)
        # Check if contour is a quad occupying at least 30% of image area
        if len(approx) == 4 and cv2.contourArea(c) > (w * h * 0.30):
            doc_cnt = approx
            break

    if doc_cnt is not None:
        pts = doc_cnt.reshape(4, 2)
        rect = np.zeros((4, 2), dtype="float32")
        
        # Order points: top-left, top-right, bottom-right, bottom-left
        s = pts.sum(axis=1)
        rect[0] = pts[np.argmin(s)]
        rect[2] = pts[np.argmax(s)]

        diff = np.diff(pts, axis=1)
        rect[1] = pts[np.argmin(diff)]
        rect[3] = pts[np.argmax(diff)]

        tl, tr, br, bl = rect
        width_a = np.sqrt(((br[0] - bl[0]) ** 2) + ((br[1] - bl[1]) ** 2))
        width_b = np.sqrt(((tr[0] - tl[0]) ** 2) + ((tr[1] - tl[1]) ** 2))
        max_w = max(int(width_a), int(width_b))

        height_a = np.sqrt(((tr[0] - br[0]) ** 2) + ((tr[1] - br[1]) ** 2))
        height_b = np.sqrt(((tl[0] - bl[0]) ** 2) + ((tl[1] - bl[1]) ** 2))
        max_h = max(int(height_a), int(height_b))

        if max_w > 100 and max_h > 100:
            dst = np.array([
                [0, 0],
                [max_w - 1, 0],
                [max_w - 1, max_h - 1],
                [0, max_h - 1]
            ], dtype="float32")

            M = cv2.getPerspectiveTransform(rect, dst)
            warped = cv2.warpPerspective(image, M, (max_w, max_h))
            return warped, True

    return image, False

def preprocess_document_image(
    image_input: Any,
    output_dir: Optional[str] = None
) -> Dict[str, Any]:
    """Execute complete document preprocessing pipeline.

    Stages:
    Original -> Resize -> Perspective Check -> Noise Removal -> Grayscale -> CLAHE -> Sharpen -> Threshold

    Args:
        image_input: File path or OpenCV BGR numpy array.
        output_dir: Optional directory to store preprocessed visualization.

    Returns:
        Dict with preprocessed grayscale, binary thresholded image, and metadata.
    """
    if isinstance(image_input, str):
        img = cv2.imread(image_input)
        if img is None:
            raise ValueError(f"Unable to read image at: {image_input}")
        base_name = os.path.splitext(os.path.basename(image_input))[0]
    else:
        img = image_input
        base_name = "image"

    # 1. Resize to standardized width
    resized = resize_image(img, target_width=1000)

    # 2. Perspective warp if card border is visible
    warped, perspective_corrected = correct_perspective(resized)

    # 3. Grayscale conversion
    if len(warped.shape) == 3:
        gray = cv2.cvtColor(warped, cv2.COLOR_BGR2GRAY)
    else:
        gray = warped

    # 4. Bilateral filtering for noise removal while preserving crisp text edges
    denoised = cv2.bilateralFilter(gray, 7, 50, 50)

    # 5. Deskewing
    deskewed, skew_angle = deskew_image(denoised)

    # 6. Contrast enhancement (CLAHE)
    enhanced = enhance_contrast(deskewed)

    # 7. Text edge sharpening
    sharpened = sharpen_image(enhanced)

    # 8. Adaptive Otsu thresholding for clean binary text mask
    _, binary = cv2.threshold(sharpened, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)

    # Save visualization if requested
    saved_path = None
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
        saved_path = os.path.join(output_dir, f"preprocessed_{base_name}.png")
        cv2.imwrite(saved_path, sharpened)

    return {
        'original_bgr': resized,
        'gray': deskewed,
        'enhanced': sharpened,
        'binary': binary,
        'skew_angle': round(skew_angle, 2),
        'perspective_corrected': perspective_corrected,
        'saved_path': saved_path
    }
