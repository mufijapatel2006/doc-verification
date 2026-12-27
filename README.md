# AI-Based Government Document Verification and Authenticity Detection System

![Python 3.11+](https://img.shields.io/badge/Python-3.11+-blue.svg)
![Flask](https://img.shields.io/badge/Framework-Flask-green.svg)
![OpenCV](https://img.shields.io/badge/CV-OpenCV-red.svg)
![Scikit-Learn](https://img.shields.io/badge/ML-RandomForest-orange.svg)
![License](https://img.shields.io/badge/License-Academic%20Research-purple.svg)

An end-to-end, multi-tier Computer Vision, OCR, and Machine Learning platform designed to analyze government-issued documents (such as **Aadhaar Cards**, **PAN Cards**, and government certificates) to determine whether an uploaded document appears to be genuine, valid, altered, or suspicious.

---

## ⚠️ Academic Disclaimer

> **IMPORTANT**: This system provides an AI-assisted document authenticity assessment for academic and demonstration purposes. It does **not** claim to provide legal or official government authentication. Official identity verification must be performed through authorized government or regulated channels (such as UIDAI or the Income Tax Department).
>
> In accordance with ethical standards, this repository does **not** perform scraping or unauthorized access to government databases. Instead, it implements mathematical format validation, local forensic image analysis, and a pluggable verification provider abstraction designed to connect to authorized enterprise APIs in production.

---

## 1. Problem Statement & Motivation

Government-issued identity cards are widely used for Know-Your-Customer (KYC) onboarding in banking, telecom, recruitment, and higher education. However, digital image editing tools allow malicious actors to forge or alter documents through:
1. **Text Splicing**: Digitally overlaying new names, dates of birth, or identification numbers using photo editors.
2. **Copy-Move Forgery**: Duplicating valid logos, signatures, or official emblems across document zones.
3. **Double Compression Anomalies**: Re-compressing manipulated zones at varying JPEG quality levels.
4. **Blurring & Inpainting**: Digitally smoothing or erasing critical security markers.

Standard text verification alone cannot detect these pixel-level alterations. This project bridges that gap by combining **Computer Vision forensics**, **Error Level Analysis (ELA)**, **Verhoeff checksum validation**, and **Machine Learning** into an explainable verification pipeline.

---

## 2. System Architecture

```
┌────────────────────────────────────────────────────────────────────────┐
│                        USER / WEB DASHBOARD                           │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ Upload (JPG / PNG / PDF)
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                   STAGE 1: INGESTION & SECURITY                        │
│   • File type whitelist & MIME byte validation                         │
│   • Randomized UUID filenames & access control                         │
│   • PDF rasterization (PyMuPDF at 144 DPI)                            │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│              STAGE 2: IMAGE PREPROCESSING PIPELINE (OpenCV)            │
│   • Standardized resizing (1000px width)                               │
│   • 4-point perspective warp & border cropping                         │
│   • Bilateral filtering & deskewing                                    │
│   • CLAHE contrast enhancement & edge sharpening                       │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
           ┌────────────────────────┴────────────────────────┐
           ▼                                                 ▼
┌───────────────────────────────────┐    ┌───────────────────────────────────┐
│     STAGE 3: FORENSIC VISION      │    │       STAGE 4: OCR & CHECKSUM     │
│  • Error Level Analysis (ELA)     │    │  • Tesseract OCR / Fallback Engine│
│  • Noise Inconsistency Mapping    │    │  • Regex Format Checking          │
│  • Canny / Sobel Edge Splicing    │    │  • Verhoeff Checksum Algorithm    │
│  • ORB Copy-Move Forgery Detector │    │  • 4th & 5th Character PAN Logic  │
│  • ISO/IEC 7810 ID-1 Layout Check │    │  • Demographic Extraction         │
│  • OpenCV QRCodeDetector          │    │  • PII Masking (XXXX XXXX 1234)   │
└─────────────────┬─────────────────┘    └─────────────────┬─────────────────┘
                  │                                        │
                  └───────────────────┬────────────────────┘
                                      │
                                      ▼
┌────────────────────────────────────────────────────────────────────────┐
│              STAGE 5: 12-DIMENSIONAL FEATURE VECTOR                    │
│ [Brightness, Contrast, Sharpness, Edge Density, Noise Score, ELA Score,│
│  DCT Compression, Copy-Move, OCR Conf, Text Score, Layout, QR Status]  │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│             STAGE 6: MACHINE LEARNING & ENSEMBLE ENGINE                │
│   • Scaled inference with Random Forest Classifier                     │
│   • Identity Provider Cross-Match (Mock vs Authorized API)            │
│   • Multi-tier weighted scoring & Risk Category calculation            │
│   • Explainable AI (XAI) factors ("Why authentic?" & "Concerns")      │
│   • Composite 4-panel visual report generation                         │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                       STAGE 7: AUDIT & OUTPUT                          │
│   • SQLite / MySQL database persistence (with hashed identifiers)      │
│   • Interactive Web Result with printable forensic dossier             │
│   • REST API JSON response                                             │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Technology Stack

- **Backend**: Python 3.11+, Flask 3.1, Flask-SQLAlchemy, Werkzeug
- **Machine Learning**: Scikit-Learn (Random Forest, SVM, Logistic Regression), NumPy, Pandas, Joblib
- **Computer Vision**: OpenCV (`opencv-python`), Pillow (`PIL`), PyMuPDF (`pymupdf`)
- **OCR Engine**: Pytesseract / Tesseract OCR with built-in fallback for environments without system binaries
- **Database**: SQLite (default local development) and MySQL (production configurable)
- **Frontend**: HTML5, CSS3, JavaScript, Bootstrap 5.3, Bootstrap Icons, Chart.js 4.4

---

## 4. Key Features

### A. Document Support & Format Rules
- **Aadhaar Card**:
  - Validates 12-digit format (`\b[2-9]\d{3}\s?\d{4}\s?\d{4}\b`).
  - **Verhoeff Checksum Algorithm**: Validates the 12th check digit using the dihedral group $D_5$ multiplication table.
  - Extracts Name, DOB, Gender, and Pincode.
  - Enforces masking: `XXXX XXXX 1234`.
- **PAN Card**:
  - Validates 10-character alphanumeric structure: `^[A-Z]{5}[0-9]{4}[A-Z]{1}$`.
  - **4th Character Entity Analysis**: Recognizes `P` (Individual), `C` (Company), `H` (HUF), `F` (Firm), `A` (AOP), `T` (Trust), `G` (Govt).
  - **5th Character Surname Alignment**: Verifies that the 5th character matches the applicant's surname initial.
  - Enforces masking: `ABCDE****F`.

### B. Forensic Computer Vision
1. **Error Level Analysis (ELA)**:
   - Resaves document at 90% JPEG quality.
   - Computes absolute difference: $\Delta = |I_{\text{orig}} - I_{\text{resaved}}| \times 15$.
   - Highlights spliced or re-compressed regions with a color-coded Jet heatmap.
2. **Noise Inconsistency Analysis**:
   - Evaluates high-frequency noise residuals $N = I - \text{GaussianBlur}(I)$ across local $32 \times 32$ blocks.
   - Detects digital erasure (unnaturally smooth regions) and spliced noise spikes.
3. **Edge Discontinuity & Splicing**:
   - Canny edge detection and Probabilistic Hough Transform (`cv2.HoughLinesP`).
   - Identifies unnatural rectangular boundaries around inserted text or photo regions.
4. **Copy-Move Forgery Detection**:
   - Uses ORB (Oriented FAST and Rotated BRIEF) keypoint extraction.
   - Matches descriptors using BFMatcher with Hamming distance.
   - Eliminates local text repetitions and isolates clustered spatial translation vectors $(\Delta x, \Delta y)$ indicating cloned patches.
5. **Layout & QR Analysis**:
   - Evaluates conformity to ISO/IEC 7810 ID-1 standard dimensions (aspect ratio $\approx 1.586$).
   - Detects and decodes QR codes with OpenCV; cross-references QR payload with visual OCR text.

### C. Explainable AI (XAI)
Every verification generates human-readable reasoning for presentations and viva examinations:
- **Positive Indicators**: e.g., `✓ Valid PAN structure & entity code`, `✓ Verhoeff checksum algorithm validated`, `✓ Uniform ELA compression`.
- **Potential Concerns**: e.g., `⚠ Elevated ELA variance detected`, `⚠ Copy-move feature cluster identified`, `⚠ Visual OCR and QR payload mismatch`.

### D. Verification Provider Abstraction
```
        VerificationProvider (Abstract Base Class)
                     ├── MockVerificationProvider (Development & Demo)
                     └── AuthorizedSandboxVerificationProvider (Production Enterprise Gateway)
```

---

## 5. Directory Structure

```
d:/doc verification/
├── app.py                      # Application factory and entry point
├── config.py                   # Environment configuration (SQLite/MySQL, upload limits)
├── requirements.txt            # Dependency list
├── README.md                   # System documentation
├── .env.example                # Sample environment variables
├── .gitignore                  # Git ignore rules
│
├── database/                   # Persistence Layer
│   ├── database.py             # SQLAlchemy instance
│   ├── models.py               # User, VerificationHistory, AuditLog
│   └── seed_data.py            # Initial seed users and mock registry
│
├── vision/                     # Computer Vision & Forensics
│   ├── image_quality.py        # Resolution, blur, and lighting checks
│   ├── ela_analysis.py         # Error Level Analysis & heatmap generator
│   ├── noise_analysis.py       # Local block noise variance analysis
│   ├── edge_analysis.py        # Edge discontinuity and splice line detection
│   ├── pixel_analysis.py       # Color balance and spatial intensity variance
│   ├── tampering_detection.py  # ORB copy-move forgery detection
│   ├── layout_analysis.py      # ID-1 standard aspect ratio & structural geometry
│   └── qr_detection.py         # QR code detection, decoding, and cross-matching
│
├── ocr/                        # OCR & Parsers
│   ├── text_extraction.py      # Abstract OCR engine (Tesseract + Fallback)
│   ├── aadhaar_parser.py       # Regex, Verhoeff checksum & field extraction
│   └── pan_parser.py           # PAN regex, entity code mapping & surname check
│
├── ml/                         # Machine Learning Pipeline
│   ├── preprocessing.py        # CLAHE, deskew, perspective warp pipeline
│   ├── feature_extraction.py   # 12-dimensional engineered feature extractor
│   ├── train_model.py          # Model training, comparison & evaluation
│   ├── predict.py              # Model inference wrapper
│   ├── model.pkl               # Persisted Random Forest model
│   └── scaler.pkl              # Persisted StandardScaler
│
├── verification/               # Core Verification Engine
│   ├── document_validator.py   # File validation & PyMuPDF PDF rasterization
│   ├── identity_validator.py   # Fuzzy name matching & demographic alignment
│   ├── mock_verification_api.py# Mock registry vs Authorized API abstraction
│   └── verification_engine.py  # Master multi-signal scoring engine
│
├── routes/                     # Application Blueprints
│   ├── auth_routes.py          # Login, register, logout & session control
│   ├── document_routes.py      # File upload & authenticated asset serving
│   ├── verification_routes.py  # Verification execution & REST API endpoints
│   └── dashboard_routes.py     # Analytics dashboard & history log
│
├── datasets/                   # Synthetic Training & Testing Data
│   ├── generate_dataset.py     # Synthetic document & tampering generator
│   ├── authentic/              # Synthetic authentic cards
│   └── tampered/               # Controlled tampered cards
│
├── templates/                  # Frontend UI Templates (Bootstrap 5)
│   ├── base.html               # Shared layout & global disclaimer
│   ├── index.html              # Landing page
│   ├── login.html              # Authentication login form
│   ├── register.html           # User registration form
│   ├── upload.html             # Drag-and-drop upload interface
│   ├── dashboard.html          # Analytics charts & KPI summary
│   ├── result.html             # Detailed forensic result report
│   ├── history.html            # Verification log table with filters
│   └── error.html              # User-friendly error views
│
├── static/                     # Static Web Assets
│   ├── css/style.css           # Modern dark-tech theme & print styles
│   └── js/main.js              # Upload interactions & progress animations
│
├── uploads/                    # Temporary uploaded document store
├── reports/                    # Generated forensic ELA heatmaps & artifacts
└── tests/                      # Automated Test Suite
    ├── test_vision.py          # Vision forensics unit tests
    ├── test_ocr.py             # Verhoeff checksum & parser unit tests
    ├── test_ml.py              # Feature extraction & inference tests
    └── test_verification.py    # Flask integration & end-to-end pipeline tests
```

---

## 6. Installation & Quick Start

### Step 1: Clone or Navigate to Project Directory
```powershell
cd "d:\doc verification"
```

### Step 2: Create and Activate Virtual Environment
```powershell
python -m venv .venv
.\.venv\Scripts\activate
```

### Step 3: Install Required Dependencies
```powershell
pip install -r requirements.txt
```

### Step 4: Generate Synthetic Dataset & Train ML Model
The project includes a generator that produces watermarked synthetic sample documents for authentic cards and controlled tampering variants:
```powershell
python datasets/generate_dataset.py
python ml/train_model.py
```

### Step 5: Start the Flask Application
```powershell
python app.py
```
Open your browser and navigate to:
**[http://127.0.0.1:5000](http://127.0.0.1:5000)**

---

## 7. Default Credentials for Testing

| Username | Password | Role | Description |
| :--- | :--- | :--- | :--- |
| `admin` | `Admin@12345` | `admin` | Administrator with full verification & retraining rights |
| `analyst` | `Analyst@123` | `analyst` | Verification Analyst role |

---

## 8. REST API Documentation

### 1. Upload & Verify Document
- **Endpoint**: `POST /api/verify`
- **Content-Type**: `multipart/form-data` or `application/json`
- **Parameters**:
  - `file`: Document file (`.jpg`, `.jpeg`, `.png`, `.pdf`)
  - `document_type`: `AUTO`, `PAN`, or `AADHAAR` (optional)
- **Response** (`200 OK`):
```json
{
  "verification_id": 1,
  "document_type": "PAN",
  "status": "VERIFIED",
  "risk_level": "LOW",
  "risk_score": 18.9,
  "authenticity_score": 81.1,
  "tampering_score": 16.0,
  "masked_identifier": "ABCDE****F",
  "is_duplicate": false,
  "ocr": {
    "status": "success",
    "confidence": 88.5
  },
  "identifier_validation": {
    "is_format_valid": true,
    "checksum_valid": null
  },
  "pixel_analysis": {
    "ela_score": 21.58,
    "noise_score": 100.0,
    "copy_move_detected": false
  },
  "ml_prediction": {
    "prediction": "AUTHENTIC",
    "authenticity_score": 94.3,
    "model_type": "RandomForestClassifier"
  },
  "explainability": {
    "why_authentic": [
      "Identifier conforms to official PAN structural specifications.",
      "Error Level Analysis indicates uniform, consistent JPEG compression.",
      "Random Forest ML model classified document as authentic (94.3% probability)."
    ],
    "potential_concerns": []
  },
  "disclaimer": "This system provides an AI-assisted document authenticity assessment for academic/demo purposes..."
}
```

### 2. Fetch Result by Record ID
- **Endpoint**: `GET /api/result/<id>`
- **Response**: Full structured JSON history record.

### 3. Model Status & Feature Importances
- **Endpoint**: `GET /api/model-status`
- **Response**: Returns current model type, persistence status, and feature importance percentages.

### 4. Dashboard Metrics for Chart.js
- **Endpoint**: `GET /api/dashboard`
- **Response**: Aggregated counts, status distributions, and risk tier buckets.

---

## 9. Running the Automated Test Suite

Run the full automated test suite using `unittest`:
```powershell
.\.venv\Scripts\python -m unittest discover -s tests
```
The test suite validates:
- **Verhoeff checksum algorithm** on positive and negative 12-digit numbers.
- **PAN regular expression validation** and surname matching.
- **Masking integrity** ensuring raw PII is never exposed.
- **Computer vision forensics** (image quality, ELA, noise, edges, copy-move, layout).
- **ML feature extraction** structure (12-dimensional vector) and inference.
- **End-to-end verification pipeline** and API endpoints.

---

## 10. Security & Privacy Considerations

1. **PII Masking**: Raw Aadhaar numbers are masked as `XXXX XXXX 1234` and PAN numbers as `ABCDE****F`.
2. **Duplicate Detection**: Calculated via irreversible cryptographic SHA-256 hashes (`identifier_hash`) to identify duplicate submissions without storing plaintext PII.
3. **Secure Filenames**: Server-side files are renamed to random UUIDs (`doc_<uuid>.ext`) to prevent path traversal and arbitrary file overwrite attacks.
4. **MIME Magic Byte Validation**: Inspects initial byte signatures (`b'\xff\xd8\xff'` for JPEG, `b'\x89PNG'` for PNG, `b'%PDF'` for PDF) to reject renamed executables.
5. **No PII in Logs**: Audit logs record only anonymized event types, timestamps, and safe metadata.

---

## 11. Academic Presentation & Viva Highlights

When demonstrating this project for an academic defense or viva:
1. **Explain the 8-Tier Pipeline**: Show how visual forensics (ELA, noise, copy-move), textual validation (Verhoeff checksum), and machine learning complement each other.
2. **Demonstrate ELA Quad-View**: Upload a tampered document to display the visual difference in the ELA heatmap and explain why re-saved JPEG blocks reveal forgery.
3. **Highlight the Verhoeff Algorithm**: Explain the dihedral group $D_5$ mathematics behind Aadhaar checksum validation.
4. **Showcase the Provider Abstraction**: Explain how the `BaseVerificationProvider` decouples document authenticity detection from government identity lookup, ensuring legal compliance while remaining architecturally ready for authorized production APIs.

---

## 12. License

This project is developed strictly for **academic research, demonstration, and educational purposes**.
