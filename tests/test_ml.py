import unittest
import os
import numpy as np

from ml.feature_extraction import extract_document_features, FEATURE_NAMES
from ml.predict import get_classifier

class TestMLPipeline(unittest.TestCase):

    def test_feature_vector_structure(self):
        self.assertEqual(len(FEATURE_NAMES), 12)
        # Check against authentic dataset image
        sample_path = os.path.join('datasets', 'authentic', 'auth_pan_001.jpg')
        if os.path.exists(sample_path):
            vec, meta = extract_document_features(sample_path)
            self.assertEqual(vec.shape, (12,))
            self.assertFalse(np.isnan(vec).any())
            self.assertIn('quality', meta)
            self.assertIn('ela', meta)

    def test_classifier_inference(self):
        classifier = get_classifier()
        # Create dummy feature vector
        dummy_features = np.array([210.0, 50.0, 300.0, 0.04, 15.0, 12.0, 10.0, 5.0, 90.0, 0.9, 90.0, 1.0])
        pred = classifier.predict(dummy_features)
        
        self.assertEqual(pred['status'], 'success')
        self.assertIn(pred['prediction'], ['AUTHENTIC', 'TAMPERED'])
        self.assertGreaterEqual(pred['authenticity_score'], 0.0)
        self.assertLessEqual(pred['authenticity_score'], 100.0)

if __name__ == '__main__':
    unittest.main()
