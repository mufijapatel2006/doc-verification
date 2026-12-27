"""Model Inference and Prediction Module.

Loads the trained machine learning classifier and scaler to predict document
authenticity and quantify tampering probability.
"""
import os
import logging
import numpy as np
import joblib
from typing import Dict, Any, Optional

from ml.feature_extraction import FEATURE_NAMES

logger = logging.getLogger(__name__)

class DocumentClassifier:
    """Document classification wrapper for inference."""
    
    def __init__(self, model_dir: Optional[str] = None):
        self.model_dir = model_dir or os.path.dirname(__file__)
        self.model_path = os.path.join(self.model_dir, 'model.pkl')
        self.scaler_path = os.path.join(self.model_dir, 'scaler.pkl')
        self.model = None
        self.scaler = None
        self.load_model()

    def load_model(self) -> bool:
        """Attempt to load persisted model and scaler from disk."""
        if os.path.exists(self.model_path) and os.path.exists(self.scaler_path):
            try:
                self.model = joblib.load(self.model_path)
                self.scaler = joblib.load(self.scaler_path)
                logger.info(f"Loaded trained ML model from {self.model_path}")
                return True
            except Exception as e:
                logger.error(f"Error loading model artifacts: {e}")
                self.model = None
                self.scaler = None
        return False

    def predict(self, feature_vector: np.ndarray) -> Dict[str, Any]:
        """Predict whether document is authentic (0) or tampered (1).

        Args:
            feature_vector: 1D or 2D numpy array of 12 features.

        Returns:
            Dict containing label, probabilities, and model explanation.
        """
        features_2d = feature_vector.reshape(1, -1)

        if self.model is not None and self.scaler is not None:
            try:
                # Scale features using training scaler
                scaled_features = self.scaler.transform(features_2d)
                prediction = int(self.model.predict(scaled_features)[0])
                probabilities = self.model.predict_proba(scaled_features)[0]
                
                # Class 0: Authentic, Class 1: Tampered
                prob_authentic = float(probabilities[0])
                prob_tampered = float(probabilities[1])

                # Get feature importances if available (Random Forest)
                importances = {}
                if hasattr(self.model, 'feature_importances_'):
                    raw_imp = self.model.feature_importances_
                    importances = {
                        FEATURE_NAMES[i]: round(float(raw_imp[i]), 4)
                        for i in range(len(FEATURE_NAMES))
                    }

                return {
                    'status': 'success',
                    'prediction': 'TAMPERED' if prediction == 1 else 'AUTHENTIC',
                    'authenticity_score': round(prob_authentic * 100.0, 1),
                    'tampering_probability': round(prob_tampered * 100.0, 1),
                    'model_type': type(self.model).__name__,
                    'is_fallback': False,
                    'feature_importances': importances
                }
            except Exception as e:
                logger.error(f"Prediction inference failed: {e}")

        # Heuristic Rule-Based Fallback when model is not yet trained
        # Features order:
        # 0: brightness, 1: contrast, 2: sharpness, 3: edge_density, 4: noise_score,
        # 5: ela_score, 6: compression_score, 7: copy_move_score, 8: ocr_confidence,
        # 9: text_consistency, 10: layout_consistency, 11: qr_status
        f = feature_vector.flatten()
        noise_s = f[4] if len(f) > 4 else 0.0
        ela_s = f[5] if len(f) > 5 else 0.0
        copymove_s = f[7] if len(f) > 7 else 0.0
        ocr_conf = f[8] if len(f) > 8 else 50.0
        text_cons = f[9] if len(f) > 9 else 0.5

        # Weighted tampering penalty
        tampering_signal = (ela_s * 0.35) + (copymove_s * 0.35) + (noise_s * 0.20) + ((1.0 - text_cons) * 20.0)
        prob_tampered = min(1.0, max(0.0, tampering_signal / 100.0))
        prob_authentic = 1.0 - prob_tampered

        is_tampered = prob_tampered > 0.45

        return {
            'status': 'success',
            'prediction': 'TAMPERED' if is_tampered else 'AUTHENTIC',
            'authenticity_score': round(prob_authentic * 100.0, 1),
            'tampering_probability': round(prob_tampered * 100.0, 1),
            'model_type': 'RuleBasedHeuristicEstimator (Train dataset to activate ML)',
            'is_fallback': True,
            'feature_importances': {}
        }

_classifier_instance = None

def get_classifier() -> DocumentClassifier:
    global _classifier_instance
    if _classifier_instance is None:
        _classifier_instance = DocumentClassifier()
    return _classifier_instance
