"""Pixel Difference and Intensity Statistics Module.

Analyzes color balance, channel variance, and local intensity deviations
to detect pasted patches or modified regions.
"""
import cv2
import numpy as np
from typing import Dict, Any, Union

def analyze_pixel_statistics(image_input: Union[str, np.ndarray]) -> Dict[str, Any]:
    """Calculate color channel distributions, pixel variance, and anomalous shifts.

    Args:
        image_input: File path or OpenCV BGR numpy array.

    Returns:
        Dict with channel metrics, variance, and pixel anomaly score.
    """
    if isinstance(image_input, str):
        img = cv2.imread(image_input)
        if img is None:
            return {'status': 'error', 'pixel_score': 0.0, 'message': 'Image load failed'}
    else:
        img = image_input

    # Channel means and std
    b_mean, g_mean, r_mean = [float(np.mean(img[:, :, c])) for c in range(3)]
    b_std, g_std, r_std = [float(np.std(img[:, :, c])) for c in range(3)]

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    overall_mean = float(np.mean(gray))
    overall_var = float(np.var(gray))
    overall_std = float(np.std(gray))

    # Local intensity variance across 16 grid regions (4x4)
    h, w = gray.shape
    h_step, w_step = h // 4, w // 4
    quadrant_means = []

    for r in range(4):
        for c in range(4):
            quad = gray[r * h_step:(r + 1) * h_step, c * w_step:(c + 1) * w_step]
            quadrant_means.append(float(np.mean(quad)))

    quadrant_std = float(np.std(quadrant_means))
    
    # Calculate color imbalance
    color_spread = max(b_mean, g_mean, r_mean) - min(b_mean, g_mean, r_mean)

    # Pixel anomaly score (0 - 100)
    # Extremely low variance (< 200) means washed out / unnatural; huge quadrant disparity (> 45) hints at pasted patches
    quad_penalty = min(50.0, (quadrant_std / 50.0) * 40.0)
    spread_penalty = min(30.0, (color_spread / 100.0) * 30.0)
    
    pixel_anomaly_score = min(100.0, quad_penalty + spread_penalty)

    return {
        'status': 'success',
        'overall_mean': round(overall_mean, 2),
        'overall_std': round(overall_std, 2),
        'channel_means': {
            'blue': round(b_mean, 2),
            'green': round(g_mean, 2),
            'red': round(r_mean, 2)
        },
        'channel_std': {
            'blue': round(b_std, 2),
            'green': round(g_std, 2),
            'red': round(r_std, 2)
        },
        'spatial_intensity_variation': round(quadrant_std, 2),
        'color_spread': round(color_spread, 2),
        'pixel_anomaly_score': round(pixel_anomaly_score, 2)
    }
