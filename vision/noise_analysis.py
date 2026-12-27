"""Noise Inconsistency Analysis Module.

Detects manipulation via statistical discrepancies in local sensor noise,
paper grain, or cloned/in-painted unnaturally smooth regions.
"""
import cv2
import numpy as np
from typing import Dict, Any, Union

def analyze_noise_inconsistency(
    image_input: Union[str, np.ndarray],
    block_size: int = 32
) -> Dict[str, Any]:
    """Analyze noise distribution across local document blocks to detect forgery.

    Args:
        image_input: File path or OpenCV BGR image array.
        block_size: Size of local window grid (default 32x32 pixels).

    Returns:
        Dict with noise statistics, inconsistency metrics, and anomaly scores.
    """
    if isinstance(image_input, str):
        img = cv2.imread(image_input)
        if img is None:
            return {'status': 'error', 'noise_score': 0.0, 'message': 'Image load failure'}
    else:
        img = image_input

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    height, width = gray.shape

    # Extract high-frequency noise component: N = I - GaussianBlur(I)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    noise_residual = cv2.absdiff(gray, blurred)

    block_variances = []
    smooth_blocks = 0
    total_blocks = 0

    h_blocks = height // block_size
    w_blocks = width // block_size

    for i in range(h_blocks):
        for j in range(w_blocks):
            y1 = i * block_size
            y2 = y1 + block_size
            x1 = j * block_size
            x2 = x1 + block_size

            block = noise_residual[y1:y2, x1:x2]
            var = float(np.var(block))
            block_variances.append(var)
            total_blocks += 1

            # Detect abnormally smooth regions (typical of digital erasure/white-out)
            if var < 0.8:
                smooth_blocks += 1

    if not block_variances:
        return {'status': 'error', 'noise_score': 0.0, 'message': 'Image too small for block analysis'}

    variances_np = np.array(block_variances)
    median_var = float(np.median(variances_np))
    std_var = float(np.std(variances_np))
    mean_var = float(np.mean(variances_np))

    # Coefficient of variation (CV = std / mean) of local noise
    cv_score = std_var / (mean_var + 1e-5)

    # Detect localized noise outliers (> median + 3 * std)
    high_noise_outliers = int(np.sum(variances_np > (median_var + 3.0 * (std_var + 1e-3))))
    smooth_ratio = smooth_blocks / max(1, total_blocks)

    # Compute a normalized noise anomaly score (0 - 100)
    # High CV + presence of high outliers or unnaturally smooth blocks indicates splicing
    cv_penalty = min(50.0, cv_score * 35.0)
    outlier_penalty = min(30.0, high_noise_outliers * 4.0)
    smooth_penalty = min(20.0, smooth_ratio * 100.0)

    noise_score = min(100.0, cv_penalty + outlier_penalty + smooth_penalty)
    is_inconsistent = noise_score > 50.0 or high_noise_outliers > 4

    return {
        'status': 'success',
        'mean_local_noise': round(mean_var, 3),
        'noise_std': round(std_var, 3),
        'noise_coefficient_of_variation': round(cv_score, 3),
        'smooth_blocks_count': smooth_blocks,
        'smooth_ratio': round(smooth_ratio, 4),
        'noise_outliers_count': high_noise_outliers,
        'noise_score': round(noise_score, 2),
        'is_inconsistent': is_inconsistent
    }
