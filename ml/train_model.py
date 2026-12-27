"""ML Model Training Pipeline.

Extracts features from authentic and tampered document datasets, evaluates
RandomForest, LogisticRegression, and SVM classifiers, prints performance metrics,
and saves the trained model.pkl and scaler.pkl artifacts.
"""
import os
import sys
import glob
import logging
import numpy as np
import pandas as pd
import joblib
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix, classification_report

# Ensure project root is in sys.path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from ml.feature_extraction import extract_document_features, FEATURE_NAMES

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def build_dataset_from_directories(data_dir: str):
    """Scan authentic and tampered directories and extract features.

    Label 0: Authentic
    Label 1: Tampered
    """
    authentic_dir = os.path.join(data_dir, 'authentic')
    tampered_dir = os.path.join(data_dir, 'tampered')

    exts = ('*.jpg', '*.jpeg', '*.png')
    auth_files = []
    for ext in exts:
        auth_files.extend(glob.glob(os.path.join(authentic_dir, ext)))

    tamp_files = []
    for ext in exts:
        tamp_files.extend(glob.glob(os.path.join(tampered_dir, ext)))

    logger.info(f"Found {len(auth_files)} authentic and {len(tamp_files)} tampered sample documents.")

    if len(auth_files) == 0 and len(tamp_files) == 0:
        raise ValueError(
            f"No training images found in {authentic_dir} or {tampered_dir}. "
            "Run datasets/generate_dataset.py first to create synthetic demo data."
        )

    X_list = []
    y_list = []

    # Extract authentic samples
    for fpath in auth_files:
        try:
            feats, _ = extract_document_features(fpath)
            X_list.append(feats)
            y_list.append(0)
        except Exception as e:
            logger.warning(f"Skipping {fpath}: {e}")

    # Extract tampered samples
    for fpath in tamp_files:
        try:
            feats, _ = extract_document_features(fpath)
            X_list.append(feats)
            y_list.append(1)
        except Exception as e:
            logger.warning(f"Skipping {fpath}: {e}")

    X = np.array(X_list, dtype=np.float32)
    y = np.array(y_list, dtype=np.int32)

    return X, y

def train_and_evaluate(dataset_dir: str = None, save_dir: str = None):
    """Train Random Forest model and compare with Logistic Regression and SVM."""
    if dataset_dir is None:
        dataset_dir = os.path.join(BASE_DIR, 'datasets')
    if save_dir is None:
        save_dir = os.path.join(BASE_DIR, 'ml')

    os.makedirs(save_dir, exist_ok=True)

    logger.info("Extracting features from dataset...")
    X, y = build_dataset_from_directories(dataset_dir)
    total_samples = len(y)

    print("\n" + "="*60)
    print("AI GOVERNMENT DOCUMENT VERIFIER: ML MODEL TRAINING")
    print("="*60)
    print(f"Total Samples: {total_samples}")
    print(f"Class 0 (Authentic): {np.sum(y == 0)}")
    print(f"Class 1 (Tampered):   {np.sum(y == 1)}")

    if total_samples < 20:
        print("\n[WARNING] Dataset is very small (< 20 samples).")
        print("This model is strictly an academic demonstration prototype and not for production use.")

    # Check for NaN / Inf
    X = np.nan_to_num(X, nan=0.0, posinf=100.0, neginf=0.0)

    # Train / Test split (80% train, 20% test, with stratify if multiple samples)
    stratify = y if len(np.unique(y)) > 1 and np.min(np.bincount(y)) > 1 else None
    test_size = 0.2 if total_samples >= 10 else 0.5
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=42, stratify=stratify
    )

    # Feature Scaling: Fit scaler strictly on training split
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    # Models to compare
    models = {
        'Random Forest (Primary)': RandomForestClassifier(n_estimators=100, max_depth=6, random_state=42),
        'Logistic Regression': LogisticRegression(max_iter=500, random_state=42),
        'Support Vector Machine (RBF)': SVC(probability=True, random_state=42)
    }

    results = {}
    best_model = None
    best_f1 = -1.0

    print("\n--- MODEL COMPARISON & BENCHMARKING ---")
    for name, clf in models.items():
        clf.fit(X_train_scaled, y_train)
        y_pred = clf.predict(X_test_scaled)

        acc = accuracy_score(y_test, y_pred)
        prec = precision_score(y_test, y_pred, zero_division=0)
        rec = recall_score(y_test, y_pred, zero_division=0)
        f1 = f1_score(y_test, y_pred, zero_division=0)

        results[name] = {
            'Accuracy': acc,
            'Precision': prec,
            'Recall': rec,
            'F1-Score': f1,
            'Model': clf
        }

        print(f"\nModel: {name}")
        print(f"  Accuracy:  {acc * 100:.2f}%")
        print(f"  Precision: {prec * 100:.2f}%")
        print(f"  Recall:    {rec * 100:.2f}%")
        print(f"  F1-Score:  {f1 * 100:.2f}%")

        if 'Random Forest' in name:
            best_model = clf
            best_f1 = f1

    # Detailed evaluation for chosen Random Forest model
    print("\n" + "-"*60)
    print("DETAILED EVALUATION: Random Forest Classifier")
    print("-"*60)
    rf_pred = best_model.predict(X_test_scaled)
    cm = confusion_matrix(y_test, rf_pred)
    print("Confusion Matrix:")
    print("                 Predicted Authentic   Predicted Tampered")
    print(f"Actual Authentic       {cm[0][0]:<20} {cm[0][1] if len(cm[0]) > 1 else 0}")
    if len(cm) > 1:
        print(f"Actual Tampered        {cm[1][0]:<20} {cm[1][1] if len(cm[1]) > 1 else 0}")

    print("\nClassification Report:")
    print(classification_report(y_test, rf_pred, target_names=['Authentic', 'Tampered'], zero_division=0))

    # Feature Importances
    print("\nFeature Importances:")
    importances = best_model.feature_importances_
    sorted_idx = np.argsort(importances)[::-1]
    for idx in sorted_idx:
        print(f"  - {FEATURE_NAMES[idx]:<22}: {importances[idx] * 100:.2f}%")

    # Persist model and scaler
    model_path = os.path.join(save_dir, 'model.pkl')
    scaler_path = os.path.join(save_dir, 'scaler.pkl')

    joblib.dump(best_model, model_path)
    joblib.dump(scaler, scaler_path)
    logger.info(f"Successfully saved trained model to {model_path}")
    logger.info(f"Successfully saved scaler to {scaler_path}")

    return {
        'model_path': model_path,
        'scaler_path': scaler_path,
        'results': results,
        'total_samples': total_samples
    }

if __name__ == '__main__':
    train_and_evaluate()
