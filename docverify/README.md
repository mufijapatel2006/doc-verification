# DocVerify — AI-Powered Identity Document Verification & Authenticity Detection System

[![Python 3.11](https://img.shields.io/badge/Python-3.11-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688.svg)](https://fastapi.tiangolo.com/)
[![scikit-learn](https://img.shields.io/badge/ML-RandomForest-F7931E.svg)](https://scikit-learn.org/)
[![React Vite](https://img.shields.io/badge/Frontend-React%20%2B%20Vite%20%2B%20Tailwind-61DAFB.svg)](https://vitejs.dev/)
[![SQLite](https://img.shields.io/badge/Database-SQLite-003B57.svg)](https://www.sqlite.org/)
[![Tests](https://img.shields.io/badge/pytest-32%20passed-brightgreen.svg)]()

> **Notice & Disclaimer**:  
> **DocVerify is an academic demonstration tool.** All document classification, OCR extraction, and field verification logic is performed locally against synthetic sample documents and mathematical/formatting rules. It is **not** connected to any government database (such as UIDAI, Income Tax Department, or Ministry of External Affairs).

---

## 1. System Architecture

DocVerify implements an end-to-end multi-layer pipeline:

```
[Uploaded Document Image / PDF]
              │
              ▼
   ┌───────────────────────┐
   │ OpenCV Preprocessing  │ (Grayscale, Bilateral Filter, Deskew, CLAHE)
   └──────────┬────────────┘
              │
              ▼
   ┌───────────────────────┐
   │    Tesseract OCR      │ (Text transcript & layout density estimation)
   └──────────┬────────────┘
              │
              ▼
   ┌───────────────────────┐
   │  Feature Extraction   │ (12-dimensional explicit feature vector)
   └──────────┬────────────┘
              │
              ▼
   ┌───────────────────────┐
   │ Random Forest Model   │ (Trained on synthetic samples; classifies:
   └──────────┬────────────┘  Aadhaar, PAN, Passport, Driving License, Unknown)
              │
              ▼
   ┌───────────────────────┐
   │ Rules-Based Engine    │ (Validates ID format, entity codes, repeated digits)
   └──────────┬────────────┘
              │
              ▼
   ┌───────────────────────┐
   │ SQLite / UI Response  │ (Persists audit log & renders real-time dashboard)
   └───────────────────────┘
```

### The 12-Dimensional Feature Vector
Rather than relying on an over-parameterized CNN that requires tens of thousands of real sensitive documents, DocVerify uses an interpretable, robust **RandomForestClassifier** fed by 12 explicit signals:
1. `kw_income_tax_department` (Binary keyword presence)
2. `kw_permanent_account_number` (Binary keyword presence)
3. `kw_government_of_india` (Binary keyword presence)
4. `kw_unique_identification_authority` (Binary keyword presence)
5. `kw_driving_licence` (Binary keyword presence)
6. `kw_passport` (Binary keyword presence)
7. `regex_aadhaar` (`\d{4}\s?\d{4}\s?\d{4}`)
8. `regex_pan` (`[A-Z]{5}[0-9]{4}[A-Z]`)
9. `regex_passport` (`[A-PR-WY][0-9]{7}`)
10. `regex_driving_license` (`[A-Z]{2}[0-9]{2}\s?[0-9]{11}`)
11. `aspect_ratio` (Width / Height ratio)
12. `text_density` (Extracted characters / Total pixel count)

---

## 2. Field Validation Rules

| Document Type | Format Pattern | Specific Validation Rules |
| :--- | :--- | :--- |
| **Aadhaar Card** | `\d{4}\s?\d{4}\s?\d{4}` (12 digits) | Rejects strings where all 12 digits are identical (e.g., `0000 0000 0000` or `1111 1111 1111`). |
| **PAN Card** | `[A-Z]{5}[0-9]{4}[A-Z]` (10 chars) | Evaluates 4th character entity code (`P` = Individual, `C` = Company, `H` = HUF, `F` = Firm, `T` = Trust, etc.). If non-standard, flags as **Format Suspicious** rather than hard-failing. |
| **Indian Passport** | `[A-PR-WY][0-9]{7}` (8 chars) | 1 uppercase letter excluding `Q`, `X`, and `Z` followed by 7 digits. |
| **Driving License** | `[A-Z]{2}[0-9]{2}[-\s]?[0-9]{11}` | 2-letter state code + 2-digit RTO code + 11-digit serial number. |
| **Unknown** | N/A | Returned when confidence falls below acceptance threshold. |

---

## 3. Installation & Setup

### Prerequisites
- Python 3.11+
- Node.js 18+ and npm
- Tesseract OCR (optional for synthetic preset tests, required for real camera uploads)

#### Installing Tesseract OCR:
- **Ubuntu / Debian**:
  ```bash
  sudo apt update && sudo apt install -y tesseract-ocr
  ```
- **macOS**:
  ```bash
  brew install tesseract
  ```
- **Windows**:
  Download and install from the [UB-Mannheim Tesseract Wiki](https://github.com/UB-Mannheim/tesseract/wiki) and ensure the install path (e.g., `C:\Program Files\Tesseract-OCR`) is added to system `PATH`.

---

### Step 1: Backend Setup & Synthetic Training

```bash
# 1. Navigate to repository root
cd "d:\doc verification"

# 2. Activate virtual environment
.\.venv\Scripts\Activate.ps1    # On Windows PowerShell
# source .venv/bin/activate       # On Linux/macOS

# 3. Install backend dependencies
pip install -r docverify/backend/requirements.txt

# 4. Generate 200 synthetic identity documents
python docverify/backend/ml/generate_synthetic_dataset.py

# 5. Train Random Forest model and output metrics
python docverify/backend/ml/train_model.py
```

### Step 2: Running Automated Tests

```bash
pytest docverify/backend/tests/ -v
```
*(Runs 32 unit and API integration tests covering all validation rules and endpoints).*

---

### Step 3: Running the Application

#### Start Backend API (Port 8000)
```bash
cd docverify/backend
uvicorn main:app --reload --port 8000
```

#### Start Frontend UI (Port 5173)
In a separate terminal:
```bash
cd docverify/frontend
npm install
npm run dev
```

Open your browser to `http://localhost:5173`.

---

## 4. API Reference

### `GET /api/health`
Health check endpoint.
```json
{ "status": "ok" }
```

### `POST /api/upload`
Upload a document image (`multipart/form-data`) with key `file`.
- **Allowed Formats**: `.jpg`, `.jpeg`, `.png`, `.webp`, `.pdf`
- **Max File Size**: 10 MB

#### Sample Response:
```json
{
  "document_type": "PAN",
  "confidence": 0.98,
  "extracted_fields": {
    "id_number": "ABCPE1234F",
    "name": "AARAV SHARMA",
    "dob": "14/08/1992"
  },
  "format_valid": true,
  "validation_reason": "Matches standard PAN format (Individual - code 'P')",
  "processed_at": "2026-09-16T09:20:00Z"
}
```

### `GET /api/history`
Query parameters:
- `limit` (int, default: 20, range: 1–100)
- `offset` (int, default: 0)

#### Sample Response:
```json
{
  "total": 42,
  "limit": 20,
  "offset": 0,
  "items": [
    {
      "id": 1,
      "document_type": "PAN",
      "confidence": 0.98,
      "id_number": "ABCPE1234F",
      "name": "AARAV SHARMA",
      "dob": "14/08/1992",
      "format_valid": true,
      "validation_reason": "Matches standard PAN format (Individual - code 'P')",
      "processed_at": "2026-09-16T09:20:00Z",
      "filename": "d3b4a2...png"
    }
  ]
}
```

### `GET /api/reports/certificate/{record_id}`
Generates and downloads a high-resolution, vector PDF Verification Certificate for the specified record.
- **Content-Type**: `application/pdf`
- **Output**: `verification_certificate_{id}.pdf` with document classification, confidence, extracted fields, diagnostic status, and academic disclaimer.

### `GET /api/reports/history.csv`
Exports the complete historical verification audit log as a CSV spreadsheet.
- **Content-Type**: `text/csv`
- **Output**: `docverify_audit_log_{timestamp}.csv` containing Record ID, Timestamp, Document Type, Confidence, Extracted ID, Name, DOB, Validity Status, and Diagnostics.

### `GET /api/samples`
Returns pre-loaded synthetic samples for 1-click frontend testing.

---

## 5. Security & Privacy Considerations
- Real sensitive documents should never be committed to source control.
- In production, uploaded temporary files should be stored in encrypted object storage (e.g., S3/GCS with KMS) with automated lifecycle deletion policies (TTL).
- Future integration points for authorized APIs (UIDAI eKYC, NSDL PAN Verification) can be slotted into `backend/validation/field_rules.py` without modifying the core classifier.
