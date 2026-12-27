"""Train and evaluate the Random Forest document classifier.

Extracts numeric feature vectors from the synthetic dataset, performs an 80/20
stratified train/test split, benchmarks the classifier, prints accuracy and
confusion matrix, and serializes the model and feature specifications into model.pkl.
"""
import os
import sys
import glob
import logging
import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

DATASET_DIR = os.path.join(BASE_DIR, "dataset")
MODEL_PATH = os.path.join(BASE_DIR, "ml", "model.pkl")

# Import feature extraction and OCR helpers
from ocr.extract_text import extract_text_from_image
from ml.feature_extraction import extract_features_from_text_and_meta, FEATURE_NAMES

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

CLASS_MAPPING = {
    "aadhaar": "Aadhaar",
    "pan": "PAN",
    "passport": "Passport",
    "driving_license": "Driving License"
}


def load_dataset() -> tuple[np.ndarray, np.ndarray]:
    """Scan dataset directory and extract 12-dim feature vectors."""
    X_list = []
    y_list = []

    for folder_name, display_name in CLASS_MAPPING.items():
        class_folder = os.path.join(DATASET_DIR, folder_name)
        image_files = glob.glob(os.path.join(class_folder, "*.png"))

        logger.info(f"Processing {len(image_files)} samples for class '{display_name}'...")
        for img_path in image_files:
            try:
                text, meta = extract_text_from_image(img_path)
                features = extract_features_from_text_and_meta(text, meta)
                X_list.append(features)
                y_list.append(display_name)
            except Exception as e:
                logger.warning(f"Error extracting features from {img_path}: {e}")

    # Also add a few negative 'Unknown' samples (plain noise or unrelated text)
    for i in range(15):
        random_noise_meta = {"aspect_ratio": 1.0, "text_density": 0.001, "width": 800, "height": 800}
        unrelated_text = f"Random shopping receipt grocery item apple milk bread total 120 {i}"
        features = extract_features_from_text_and_meta(unrelated_text, random_noise_meta)
        X_list.append(features)
        y_list.append("Unknown")

    if not X_list:
        raise ValueError(f"No training samples found in {DATASET_DIR}. Run generate_synthetic_dataset.py first.")

    X = np.array(X_list, dtype=np.float32)
    y = np.array(y_list)
    return X, y


def train():
    """Train Random Forest classifier, evaluate on held-out split, and save model.pkl."""
    X, y = load_dataset()
    classes = sorted(list(set(y)))

    print("\n" + "=" * 65)
    print("DOCVERIFY: SUPERVISED RANDOM FOREST TRAINING")
    print("=" * 65)
    print(f"Total Dataset Samples: {len(y)}")
    for cls in classes:
        print(f"  - {cls:<18}: {np.sum(y == cls)}")

    # 80/20 Stratified Split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )

    # Train RandomForestClassifier
    clf = RandomForestClassifier(
        n_estimators=100,
        max_depth=8,
        min_samples_split=2,
        random_state=42
    )
    clf.fit(X_train, y_train)

    # Evaluate on held-out test split
    y_pred = clf.predict(X_test)
    accuracy = accuracy_score(y_test, y_pred)

    print("\n" + "-" * 65)
    print("HELD-OUT EVALUATION METRICS")
    print("-" * 65)
    print(f"Overall Accuracy: {accuracy * 100:.2f}%\n")

    print("Classification Report:")
    print(classification_report(y_test, y_pred, zero_division=0))

    print("Confusion Matrix:")
    cm = confusion_matrix(y_test, y_pred, labels=clf.classes_)
    header_title = "Actual / Pred"
    header = f"{header_title:<16}" + "".join([f"{c[:10]:<12}" for c in clf.classes_])
    print(header)
    for i, row_class in enumerate(clf.classes_):
        row_str = f"{row_class[:15]:<16}" + "".join([f"{cm[i][j]:<12}" for j in range(len(clf.classes_))])
        print(row_str)

    # Feature Importances
    print("\nFeature Importances:")
    importances = clf.feature_importances_
    sorted_indices = np.argsort(importances)[::-1]
    for idx in sorted_indices:
        print(f"  - {FEATURE_NAMES[idx]:<36}: {importances[idx] * 100:.2f}%")

    # Serialize model and feature metadata together
    payload = {
        "model": clf,
        "feature_names": FEATURE_NAMES,
        "classes": clf.classes_.tolist(),
        "accuracy": float(accuracy)
    }

    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    joblib.dump(payload, MODEL_PATH)
    print(f"\n[OK] Trained model successfully written to: {MODEL_PATH}")
    return payload


if __name__ == "__main__":
    train()
