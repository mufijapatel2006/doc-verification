"""Edge Discontinuity and Tampering Detection Module.

Uses Canny edge detection, Sobel gradients, and Hough line transforms to identify
sharp artificial boundaries, spliced bounding boxes, or irregular text edges.
"""
import cv2
import numpy as np
from typing import Dict, Any, Union

def analyze_edge_discontinuities(image_input: Union[str, np.ndarray]) -> Dict[str, Any]:
    """Inspect edge characteristics to detect spliced text blocks or cut-and-paste boundaries.

    Args:
        image_input: File path or OpenCV BGR numpy array.

    Returns:
        Dict with edge density, artificial line segments, and tampering indicators.
    """
    if isinstance(image_input, str):
        img = cv2.imread(image_input)
        if img is None:
            return {'status': 'error', 'edge_score': 0.0, 'message': 'Image load failed'}
    else:
        img = image_input

    height, width = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # 1. Canny Edge Detection
    edges = cv2.Canny(gray, 75, 200)
    total_pixels = height * width
    edge_pixels = np.count_nonzero(edges)
    edge_density = float(edge_pixels / total_pixels)

    # 2. Sobel Gradient Magnitude
    sobelx = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
    sobely = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
    grad_magnitude = np.sqrt(sobelx**2 + sobely**2)
    mean_gradient = float(np.mean(grad_magnitude))
    max_gradient = float(np.max(grad_magnitude))

    # 3. Detect unnatural rectangular boundaries / splice lines using Probabilistic Hough Transform
    # Real documents have borders, but artificial cut-pastes create straight internal lines
    lines = cv2.HoughLinesP(
        edges,
        rho=1,
        theta=np.pi / 180,
        threshold=80,
        minLineLength=int(min(width, height) * 0.15),
        maxLineGap=5
    )

    suspicious_box_lines = 0
    margin_x = int(width * 0.08)
    margin_y = int(height * 0.08)

    if lines is not None:
        lines_reshaped = lines.reshape(-1, 4)
        for x1, y1, x2, y2 in lines_reshaped:
            # Check if line is strictly horizontal or vertical
            is_horizontal = abs(y2 - y1) <= 2
            is_vertical = abs(x2 - x1) <= 2

            # Check if line lies inside document body (not near outer document border)
            is_interior = (
                margin_x < x1 < width - margin_x and
                margin_x < x2 < width - margin_x and
                margin_y < y1 < height - margin_y and
                margin_y < y2 < height - margin_y
            )

            if (is_horizontal or is_vertical) and is_interior:
                suspicious_box_lines += 1

    # Anomaly score based on unnatural straight line artifacts & abnormal edge gradients
    line_penalty = min(50.0, suspicious_box_lines * 10.0)
    density_factor = 25.0 if edge_density < 0.01 or edge_density > 0.25 else 0.0
    
    edge_anomaly_score = min(100.0, line_penalty + density_factor)
    has_splice_boundaries = suspicious_box_lines >= 3

    return {
        'status': 'success',
        'edge_density': round(edge_density, 4),
        'mean_gradient': round(mean_gradient, 2),
        'max_gradient': round(max_gradient, 2),
        'suspicious_internal_lines': suspicious_box_lines,
        'edge_anomaly_score': round(edge_anomaly_score, 2),
        'has_splice_boundaries': has_splice_boundaries
    }
