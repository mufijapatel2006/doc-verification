"""Error Level Analysis (ELA) Module.

Performs JPEG compression error level analysis to detect potential splicing,
tampering, or digital modifications where pixel compression characteristics diverge.
"""
import os
import cv2
import numpy as np
from PIL import Image, ImageChops, ImageEnhance
from typing import Dict, Any, Optional

def perform_ela_analysis(
    image_path: str,
    output_dir: Optional[str] = None,
    quality: int = 90,
    scale_factor: float = 15.0
) -> Dict[str, Any]:
    """Perform Error Level Analysis on an image.

    Args:
        image_path: Absolute or relative path to the target image file.
        output_dir: Directory where the generated ELA heatmap image should be saved.
        quality: JPEG compression quality for re-saving (default 90).
        scale_factor: Multiplier to amplify pixel difference visibility.

    Returns:
        Dict containing ELA anomaly metrics, suspicious regions, and output heatmap path.
    """
    if not os.path.exists(image_path):
        return {
            'status': 'error',
            'message': f'Image path does not exist: {image_path}',
            'ela_score': 0.0,
            'is_tampered_hint': False
        }

    try:
        # Load original image using PIL
        original = Image.open(image_path).convert('RGB')
        
        # Temp file for resaved version
        temp_dir = output_dir if output_dir else os.path.dirname(image_path)
        os.makedirs(temp_dir, exist_ok=True)
        temp_resaved_path = os.path.join(temp_dir, f"_temp_ela_{os.path.basename(image_path)}.jpg")
        
        # Save at target quality and reload
        original.save(temp_resaved_path, 'JPEG', quality=quality)
        resaved = Image.open(temp_resaved_path).convert('RGB')

        # Compute absolute difference
        diff = ImageChops.difference(original, resaved)

        # Extrema of differences across RGB channels
        extrema = diff.getextrema()
        max_diff = max([ex[1] for ex in extrema])
        if max_diff == 0:
            max_diff = 1

        # Scale difference to enhance contrast
        scale = 255.0 / max_diff if max_diff > 0 else 1.0
        # Use balanced scale factor
        effective_scale = min(scale, scale_factor)
        diff_enhanced = ImageEnhance.Brightness(diff).enhance(effective_scale)

        # Convert to numpy array for numerical and contour analysis
        diff_np = np.array(diff)
        diff_gray = cv2.cvtColor(diff_np, cv2.COLOR_RGB2GRAY)

        mean_diff = float(np.mean(diff_gray))
        std_diff = float(np.std(diff_gray))
        max_val = float(np.max(diff_gray))

        # Identify anomalous local regions with error > mean + 2.5 * std
        threshold_val = mean_diff + 2.5 * std_diff
        _, thresh_map = cv2.threshold(diff_gray, min(250, int(threshold_val)), 255, cv2.THRESH_BINARY)
        
        # Find contours of high ELA difference
        contours, _ = cv2.findContours(thresh_map, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        suspicious_regions = []
        img_area = diff_gray.shape[0] * diff_gray.shape[1]

        for cnt in contours:
            area = cv2.contourArea(cnt)
            # Filter noise contours vs actual modified blocks (area between 0.05% and 25% of image)
            if 0.0005 * img_area < area < 0.25 * img_area:
                x, y, w, h = cv2.boundingRect(cnt)
                suspicious_regions.append({
                    'x': int(x),
                    'y': int(y),
                    'width': int(w),
                    'height': int(h),
                    'area': float(area)
                })

        # Generate a colorful heatmap for visualization
        enhanced_gray = cv2.cvtColor(np.array(diff_enhanced), cv2.COLOR_RGB2GRAY)
        heatmap = cv2.applyColorMap(enhanced_gray, cv2.COLORMAP_JET)

        # Draw bounding boxes of suspicious regions on heatmap
        for region in suspicious_regions:
            cv2.rectangle(
                heatmap,
                (region['x'], region['y']),
                (region['x'] + region['width'], region['y'] + region['height']),
                (0, 0, 255),
                2
            )

        # Save the ELA heatmap artifact
        ela_filename = f"ela_{os.path.splitext(os.path.basename(image_path))[0]}.jpg"
        ela_output_path = os.path.join(temp_dir, ela_filename)
        cv2.imwrite(ela_output_path, heatmap)

        # Clean up temporary resaved file
        if os.path.exists(temp_resaved_path):
            try:
                os.remove(temp_resaved_path)
            except Exception:
                pass

        # Compute normalized ELA anomaly score (0 - 100)
        # Higher score implies high localized deviation indicative of potential tampering
        region_count_factor = min(30.0, len(suspicious_regions) * 7.5)
        std_factor = min(40.0, std_diff * 3.0)
        max_factor = min(30.0, (max_val / 255.0) * 30.0)

        ela_score = min(100.0, region_count_factor + std_factor + max_factor)
        is_tampered_hint = ela_score > 45.0 or len(suspicious_regions) > 2

        return {
            'status': 'success',
            'ela_score': round(ela_score, 2),
            'mean_error': round(mean_diff, 2),
            'std_error': round(std_diff, 2),
            'max_error': round(max_val, 2),
            'suspicious_regions_count': len(suspicious_regions),
            'suspicious_regions': suspicious_regions[:5], # top 5
            'is_tampered_hint': is_tampered_hint,
            'heatmap_path': ela_output_path,
            'heatmap_filename': ela_filename
        }

    except Exception as e:
        return {
            'status': 'error',
            'message': str(e),
            'ela_score': 0.0,
            'is_tampered_hint': False
        }
