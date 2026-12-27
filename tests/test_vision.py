import unittest
import os
import cv2
import numpy as np

from vision.image_quality import assess_image_quality
from vision.ela_analysis import perform_ela_analysis
from vision.noise_analysis import analyze_noise_inconsistency
from vision.edge_analysis import analyze_edge_discontinuities
from vision.tampering_detection import detect_copy_move_forgery
from vision.layout_analysis import analyze_document_layout

class TestVisionForensics(unittest.TestCase):

    def setUp(self):
        # Create a clean synthetic ID card image array (856 x 540)
        self.img = np.full((540, 856, 3), 245, dtype=np.uint8)
        # Add simulated text line
        cv2.putText(self.img, "DEMO DOCUMENT", (100, 100), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 0), 2)
        cv2.rectangle(self.img, (50, 50), (806, 490), (100, 100, 100), 2)

    def test_image_quality(self):
        res = assess_image_quality(self.img)
        self.assertEqual(res['status'], 'success')
        self.assertEqual(res['width'], 856)
        self.assertEqual(res['height'], 540)
        self.assertGreater(res['quality_score'], 50.0)

    def test_layout_aspect_ratio(self):
        res = analyze_document_layout(self.img)
        self.assertEqual(res['status'], 'success')
        # 856 / 540 = 1.585 ~= ID-1 standard 1.586
        self.assertTrue(res['is_standard_id_ratio'])
        self.assertGreater(res['layout_score'], 40.0)

    def test_noise_analysis(self):
        res = analyze_noise_inconsistency(self.img)
        self.assertEqual(res['status'], 'success')
        self.assertIn('noise_score', res)

    def test_edge_analysis(self):
        res = analyze_edge_discontinuities(self.img)
        self.assertEqual(res['status'], 'success')
        self.assertIn('edge_density', res)

    def test_copy_move_detection(self):
        # Image with duplicated feature block
        cloned_img = self.img.copy()
        patch = cloned_img[80:160, 80:200].copy()
        cloned_img[300:380, 500:620] = patch
        
        res = detect_copy_move_forgery(cloned_img)
        self.assertEqual(res['status'], 'success')
        self.assertIn('copy_move_score', res)

if __name__ == '__main__':
    unittest.main()
