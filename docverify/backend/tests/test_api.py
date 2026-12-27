"""Integration tests for DocVerify FastAPI endpoints."""
import os
import sys
import glob
import pytest
from fastapi.testclient import TestClient

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from main import app, startup_event

client = TestClient(app)


@pytest.fixture(scope="module", autouse=True)
def init_app():
    """Trigger FastAPI startup event to initialize DB tables and load model."""
    startup_event()


def test_health_check():
    """Ensure /api/health returns 200 and status ok."""
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_list_samples():
    """Ensure /api/samples returns list of available synthetic demo images."""
    response = client.get("/api/samples")
    assert response.status_code == 200
    samples = response.json()
    assert isinstance(samples, list)
    assert len(samples) > 0
    first = samples[0]
    assert "class" in first
    assert "filename" in first
    assert "path" in first


def test_upload_invalid_extension():
    """Ensure uploading unsupported file extension returns 400 Bad Request."""
    response = client.post(
        "/api/upload",
        files={"file": ("malicious.exe", b"binarycontent", "application/octet-stream")}
    )
    assert response.status_code == 400
    assert "Unsupported file format" in response.json()["detail"]


def test_upload_empty_file():
    """Ensure uploading 0-byte file returns 400."""
    response = client.post(
        "/api/upload",
        files={"file": ("empty.png", b"", "image/png")}
    )
    assert response.status_code == 400
    assert "empty" in response.json()["detail"].lower()


def test_upload_valid_synthetic_document():
    """Ensure uploading a sample image returns valid schema and correct classification."""
    # Pick a generated synthetic image from dataset
    sample_files = glob.glob(os.path.join(BASE_DIR, "dataset", "pan", "*.png"))
    assert len(sample_files) > 0, "Synthetic dataset not generated yet"

    sample_path = sample_files[0]
    with open(sample_path, "rb") as img_file:
        response = client.post(
            "/api/upload",
            files={"file": (os.path.basename(sample_path), img_file, "image/png")}
        )

    assert response.status_code == 200
    data = response.json()

    # Check exact schema requirements
    assert "document_type" in data
    assert "confidence" in data
    assert "extracted_fields" in data
    assert "format_valid" in data
    assert "validation_reason" in data
    assert "processed_at" in data

    # Verify field structures
    assert data["document_type"] == "PAN"
    assert isinstance(data["confidence"], (float, int))
    assert data["confidence"] >= 0.5
    assert data["extracted_fields"]["id_number"] is not None
    assert data["format_valid"] is True


def test_get_history():
    """Ensure /api/history returns paginated results and records new uploads."""
    response = client.get("/api/history?limit=10&offset=0")
    assert response.status_code == 200
    data = response.json()

    assert "total" in data
    assert "limit" in data
    assert "offset" in data
    assert "items" in data
    assert isinstance(data["items"], list)
    assert data["total"] >= 1

    item = data["items"][0]
    assert "id" in item
    assert "document_type" in item
    assert "confidence" in item
    assert "format_valid" in item
    assert "processed_at" in item


def test_export_history_csv():
    """Ensure /api/reports/history.csv returns 200, text/csv, and non-empty rows."""
    response = client.get("/api/reports/history.csv")
    assert response.status_code == 200
    assert "text/csv" in response.headers.get("content-type", "")
    assert "Record ID" in response.text
    assert "Document Type" in response.text


def test_download_certificate_pdf():
    """Ensure /api/reports/certificate/{id} returns 200, application/pdf, and valid PDF bytes."""
    # First get a valid record id from history
    hist_res = client.get("/api/history?limit=1")
    items = hist_res.json()["items"]
    assert len(items) > 0, "Expected at least one history record for PDF certificate test"
    rec_id = items[0]["id"]

    pdf_res = client.get(f"/api/reports/certificate/{rec_id}")
    assert pdf_res.status_code == 200
    assert "application/pdf" in pdf_res.headers.get("content-type", "")
    assert pdf_res.content.startswith(b"%PDF-")


def test_download_certificate_not_found():
    """Ensure requesting non-existent certificate returns 404."""
    response = client.get("/api/reports/certificate/999999")
    assert response.status_code == 404

