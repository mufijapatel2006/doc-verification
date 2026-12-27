"""Copy-Move Forgery Detection Module.

Uses ORB (Oriented FAST and Rotated BRIEF) keypoint extraction, descriptor matching,
spatial distance filtering, and translation vector clustering to uncover duplicated regions.
"""
import os
import cv2
import numpy as np
from typing import Dict, Any, Union, Optional

def detect_copy_move_forgery(
    image_input: Union[str, np.ndarray],
    output_dir: Optional[str] = None,
    min_spatial_distance: float = 120.0,
    descriptor_distance_threshold: float = 35.0
) -> Dict[str, Any]:
    """Detect potential copy-move forgery in an image.

    Args:
        image_input: File path or OpenCV BGR numpy array.
        output_dir: Directory to save visualization if matches are found.
        min_spatial_distance: Minimum pixel distance between keypoints to exclude adjacent self-matches.
        descriptor_distance_threshold: Maximum Hamming distance for ORB descriptor matches.

    Returns:
        Dict with keypoint count, matched pairs, cluster scores, and copy-move status.
    """
    if isinstance(image_input, str):
        img = cv2.imread(image_input)
        if img is None:
            return {'status': 'error', 'copy_move_score': 0.0, 'message': 'Image load failed'}
        img_path = image_input
    else:
        img = image_input
        img_path = None

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    # Initialize ORB detector with adequate keypoint capacity
    orb = cv2.ORB_create(nfeatures=1200, scaleFactor=1.2, nlevels=8)
    keypoints, descriptors = orb.detectAndCompute(gray, None)

    if descriptors is None or len(keypoints) < 10:
        return {
            'status': 'success',
            'keypoints_found': len(keypoints) if keypoints else 0,
            'matched_pairs': 0,
            'clustered_pairs': 0,
            'copy_move_score': 0.0,
            'is_copy_move_detected': False,
            'visualization_path': None
        }

    # Match descriptors against themselves using BFMatcher with Hamming distance
    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=False)
    # k=3 nearest neighbors (1st will be self with dist=0, 2nd & 3rd are closest distinct features)
    matches = bf.knnMatch(descriptors, descriptors, k=3)

    valid_pairs = []
    translation_vectors = []

    for match_group in matches:
        if len(match_group) < 2:
            continue
        
        # Check second neighbor (first neighbor is the keypoint itself at distance 0)
        candidate = match_group[1]
        
        if candidate.distance < descriptor_distance_threshold:
            pt1 = keypoints[candidate.queryIdx].pt
            pt2 = keypoints[candidate.trainIdx].pt

            # Spatial distance filter: ensure they are not adjacent pixels of the same character
            spatial_dist = np.hypot(pt2[0] - pt1[0], pt2[1] - pt1[1])
            if spatial_dist >= min_spatial_distance:
                # Filter out same-line repeated letters (e.g. repeated 'E', 'A', 'O' in printed text)
                if abs(pt2[1] - pt1[1]) < 6 and abs(pt2[0] - pt1[0]) < 250:
                    continue

                valid_pairs.append((pt1, pt2))
                # Shift vector quantized to 10px bins
                dx = int(round((pt2[0] - pt1[0]) / 10.0) * 10)
                dy = int(round((pt2[1] - pt1[1]) / 10.0) * 10)
                translation_vectors.append((dx, dy))

    # Cluster translation vectors: authentic images have random scattered matches,
    # while copied regions share identical or nearly identical shift vectors (dx, dy)
    vector_counts = {}
    for vec in translation_vectors:
        vector_counts[vec] = vector_counts.get(vec, 0) + 1

    max_cluster_size = max(vector_counts.values()) if vector_counts else 0

    # Calculate copy-move suspicion score (0 - 100)
    # A genuine forged patch copy-move typically exhibits >= 8 correlated displacement vectors
    cluster_penalty = min(80.0, max(0, max_cluster_size - 4) * 15.0)
    total_pairs_factor = min(20.0, len(valid_pairs) * 0.5)
    copy_move_score = min(100.0, cluster_penalty + total_pairs_factor)

    is_copy_move_detected = max_cluster_size >= 8 or copy_move_score > 60.0

    # Visualization of matched pairs
    vis_path = None
    if output_dir and (len(valid_pairs) > 0 or is_copy_move_detected):
        os.makedirs(output_dir, exist_ok=True)
        vis_img = img.copy()
        # Draw connections between paired points
        for pt1, pt2 in valid_pairs[:30]: # draw up to 30 lines
            p1 = (int(pt1[0]), int(pt1[1]))
            p2 = (int(pt2[0]), int(pt2[1]))
            cv2.circle(vis_img, p1, 4, (0, 0, 255), -1)
            cv2.circle(vis_img, p2, 4, (255, 0, 0), -1)
            cv2.line(vis_img, p1, p2, (0, 255, 255), 1)

        filename = f"copymove_{os.path.basename(img_path) if img_path else 'sample'}.jpg"
        vis_path = os.path.join(output_dir, filename)
        cv2.imwrite(vis_path, vis_img)

    return {
        'status': 'success',
        'keypoints_found': len(keypoints),
        'matched_pairs': len(valid_pairs),
        'max_vector_cluster': max_cluster_size,
        'copy_move_score': round(copy_move_score, 2),
        'is_copy_move_detected': is_copy_move_detected,
        'visualization_path': vis_path
    }
