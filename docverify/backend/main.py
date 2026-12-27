"""FastAPI application for DocVerify document classification and field validation.

Exposes endpoints:
- GET  /api/health   : Health check
- POST /api/upload   : Multipart document upload, OCR, ML classification, field validation
- GET  /api/history  : Paginated historical verification logs
- GET  /api/samples  : Pre-loaded synthetic sample documents for 1-click UI testing
"""
import os
import sys
import uuid
import logging
from datetime import datetime, timezone
from typing import Optional, List

from fastapi import FastAPI, File, UploadFile, HTTPException, Query, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse, Response
from sqlalchemy.orm import Session
import joblib
import numpy as np

# Ensure backend root is in sys.path
BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from db.models import init_db, get_db, VerificationRecord
from ocr.extract_text import extract_text_from_image, TesseractNotInstalledError
from ml.feature_extraction import extract_features_from_text_and_meta, extract_fields, FEATURE_NAMES
from validation.field_rules import validate_document_fields
from reports.generator import generate_verification_certificate_pdf, generate_history_csv

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# Uploads directory
UPLOADS_DIR = os.path.join(BACKEND_DIR, "uploads")
DATASET_DIR = os.path.join(BACKEND_DIR, "dataset")
MODEL_PATH = os.path.join(BACKEND_DIR, "ml", "model.pkl")
os.makedirs(UPLOADS_DIR, exist_ok=True)

# Max upload size: 10 MB
MAX_FILE_SIZE = 10 * 1024 * 1024
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".pdf"}
ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp", "application/pdf"}

app = FastAPI(
    title="DocVerify API",
    description="Automated identity document classification and field validation engine",
    version="1.0.0"
)

# Enable CORS for local Vite and React development ports
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "*"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Model cache
_model_bundle = None


def load_model():
    """Load serialized RandomForestClassifier bundle."""
    global _model_bundle
    if os.path.exists(MODEL_PATH):
        try:
            _model_bundle = joblib.load(MODEL_PATH)
            logger.info(f"Successfully loaded ML model from {MODEL_PATH}")
        except Exception as e:
            logger.error(f"Failed to load model from {MODEL_PATH}: {e}")
            _model_bundle = None
    return _model_bundle


@app.on_event("startup")
def startup_event():
    """Initialize database tables and load model on startup."""
    init_db()
    load_model()


def rule_based_fallback_predict(text: str) -> tuple[str, float]:
    """Simple heuristic fallback if ML model is not yet compiled."""
    lower = (text or "").lower()
    if "income tax" in lower or "permanent account" in lower or re_search(r'[a-z]{5}[0-9]{4}[a-z]', lower):
        return "PAN", 0.90
    elif "unique identification" in lower or "uidai" in lower or re_search(r'\d{4}\s?\d{4}\s?\d{4}', lower):
        return "Aadhaar", 0.90
    elif "passport" in lower or "republic of india" in lower or re_search(r'[a-pr-wy][0-9]{7}', lower):
        return "Passport", 0.90
    elif "driving licence" in lower or "driving license" in lower or "motor vehicles" in lower:
        return "Driving License", 0.90
    return "Unknown", 0.0


def re_search(pattern, s):
    import re
    return bool(re.search(pattern, s))


@app.get("/api/health")
def health_check():
    """Smoke test endpoint."""
    return {"status": "ok"}


@app.post("/api/upload")
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Upload an identity document image or PDF, classify type, extract fields, and validate format."""
    # 1. Validate file extension
    filename = file.filename or "upload"
    ext = os.path.splitext(filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file format '{ext}'. Allowed formats: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
        )

    # 2. Read file contents and check size limit (10MB)
    contents = await file.read()
    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File exceeds maximum allowed size of 10 MB (File size: {len(contents) / (1024*1024):.1f} MB)"
        )
    if len(contents) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty (0 bytes)"
        )

    # 3. Save to disk with unique UUID filename
    unique_name = f"{uuid.uuid4().hex}{ext}"
    saved_path = os.path.join(UPLOADS_DIR, unique_name)
    with open(saved_path, "wb") as f:
        f.write(contents)

    # 4. Extract OCR text
    clean_text = ""
    meta = {"aspect_ratio": 1.58, "text_density": 0.0, "width": 800, "height": 500}

    try:
        clean_text, meta = extract_text_from_image(saved_path)
    except TesseractNotInstalledError as t_err:
        logger.error(f"Tesseract missing: {t_err}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(t_err)
        )
    except Exception as err:
        logger.warning(f"OCR reading issue: {err}")
        clean_text = ""

    # 5. Handle empty or unreadable text gracefully
    if not clean_text or len(clean_text.strip()) < 3:
        document_type = "Unknown"
        confidence = 0.0
        extracted_fields = {"id_number": None, "name": None, "dob": None}
        validation = {
            "valid_format": False,
            "reason": "Could not extract readable text from document image"
        }
    else:
        # 6. ML Feature Extraction & Classification
        features = extract_features_from_text_and_meta(clean_text, meta)
        bundle = load_model()

        if bundle and "model" in bundle:
            try:
                clf = bundle["model"]
                features_2d = features.reshape(1, -1)
                predicted_class = clf.predict(features_2d)[0]
                probabilities = clf.predict_proba(features_2d)[0]
                class_idx = list(clf.classes_).index(predicted_class)
                prob = float(probabilities[class_idx])

                document_type = predicted_class
                confidence = round(prob, 2)
            except Exception as ml_err:
                logger.error(f"Inference error: {ml_err}")
                document_type, confidence = rule_based_fallback_predict(clean_text)
        else:
            document_type, confidence = rule_based_fallback_predict(clean_text)

        # 7. Extract fields and validate
        extracted_fields = extract_fields(document_type, clean_text)
        validation = validate_document_fields(document_type, extracted_fields.get("id_number"))

    # 8. Persist in database
    now_utc = datetime.now(timezone.utc)
    record = VerificationRecord(
        document_type=document_type,
        confidence=confidence,
        id_number=extracted_fields.get("id_number"),
        name=extracted_fields.get("name"),
        dob=extracted_fields.get("dob"),
        format_valid=validation.get("valid_format", False),
        validation_reason=validation.get("reason", ""),
        raw_ocr_text=clean_text[:1000] if clean_text else "",
        filename=unique_name,
        processed_at=now_utc
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    # 9. Return exact response shape required (including database record id)
    return {
        "id": record.id,
        "document_type": document_type,
        "confidence": confidence,
        "extracted_fields": extracted_fields,
        "format_valid": validation.get("valid_format", False),
        "validation_reason": validation.get("reason", ""),
        "processed_at": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
    }


@app.get("/api/history")
def get_history(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
):
    """Retrieve paginated historical verification records from SQLite."""
    total = db.query(VerificationRecord).count()
    records = (
        db.query(VerificationRecord)
        .order_by(VerificationRecord.processed_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    return JSONResponse(
        content={
            "total": total,
            "limit": limit,
            "offset": offset,
            "items": [r.to_dict() for r in records]
        },
        headers={
            "Cache-Control": "no-cache, no-store, must-revalidate, max-age=0",
            "Pragma": "no-cache",
            "Expires": "0"
        }
    )


@app.get("/api/reports/certificate/{record_id}")
def download_certificate(record_id: int, db: Session = Depends(get_db)):
    """Generate and stream a vector PDF Verification Certificate for a record."""
    record = db.query(VerificationRecord).filter(VerificationRecord.id == record_id).first()
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Verification record #{record_id} not found"
        )

    pdf_bytes = generate_verification_certificate_pdf(record.to_dict())
    filename = f"verification_certificate_{record_id:04d}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Access-Control-Expose-Headers": "Content-Disposition"
        }
    )


@app.get("/api/reports/history.csv")
def export_history_csv(db: Session = Depends(get_db)):
    """Export complete verification audit log as a CSV spreadsheet."""
    records = (
        db.query(VerificationRecord)
        .order_by(VerificationRecord.processed_at.desc())
        .all()
    )
    csv_content = generate_history_csv([r.to_dict() for r in records])
    filename = f"docverify_audit_log_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.csv"
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Access-Control-Expose-Headers": "Content-Disposition"
        }
    )


@app.get("/api/samples")
def list_synthetic_samples():
    """List available sample images from synthetic dataset for 1-click frontend testing."""
    samples = []
    classes = ["aadhaar", "pan", "passport", "driving_license"]
    for c in classes:
        folder = os.path.join(DATASET_DIR, c)
        if os.path.exists(folder):
            files = [f for f in os.listdir(folder) if f.endswith(".png")]
            if files:
                samples.append({
                    "class": c,
                    "filename": files[0],
                    "title": c.replace("_", " ").title() + " Sample",
                    "path": f"/api/samples/{c}/{files[0]}"
                })
    return samples


@app.get("/api/samples/{class_name}/{filename}")
def get_sample_image(class_name: str, filename: str):
    """Serve synthetic demo image."""
    file_path = os.path.join(DATASET_DIR, class_name, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Sample not found")
    return FileResponse(file_path, media_type="image/png")


# Mount built React frontend static assets if dist exists
FRONTEND_DIST = os.path.join(os.path.dirname(BACKEND_DIR), "frontend", "dist")
if os.path.exists(FRONTEND_DIST):
    from fastapi.staticfiles import StaticFiles
    app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")

