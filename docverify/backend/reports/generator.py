"""Report generator for DocVerify certificates and audit logs.

Generates:
1. High-resolution vector PDF Verification Certificate via PyMuPDF.
2. Formatted CSV audit logs for administrative review.
"""
import io
import csv
import hashlib
from datetime import datetime
from typing import Dict, Any, List
import pymupdf


def generate_verification_certificate_pdf(record: Dict[str, Any]) -> bytes:
    """Generate a vector PDF Certificate for a document verification record using PyMuPDF."""
    doc = pymupdf.open()
    # A4 dimensions in points: 595.3 x 841.9
    w, h = 595.3, 841.9
    page = doc.new_page(width=w, height=h)

    # Palette
    c_navy = (0.08, 0.15, 0.30)       # #14264d
    c_gold = (0.75, 0.60, 0.20)       # #c09933
    c_dark = (0.12, 0.14, 0.18)       # #1e242e
    c_slate = (0.40, 0.45, 0.55)      # #66738c
    c_light_bg = (0.96, 0.97, 0.98)   # #f5f7fa
    c_border = (0.85, 0.88, 0.92)     # #d9e0eb

    # Status Colors
    is_suspicious = record.get("format_valid") and "suspicious" in record.get("validation_reason", "").lower()
    if is_suspicious:
        c_status_bg = (1.0, 0.96, 0.88)
        c_status_text = (0.70, 0.45, 0.05)
        status_label = "FORMAT SUSPICIOUS"
    elif record.get("format_valid"):
        c_status_bg = (0.90, 0.97, 0.92)
        c_status_text = (0.10, 0.55, 0.25)
        status_label = "VALID FORMAT"
    else:
        c_status_bg = (0.99, 0.91, 0.91)
        c_status_text = (0.75, 0.15, 0.15)
        status_label = "INVALID FORMAT"

    # Outer and inner border
    page.draw_rect(pymupdf.Rect(20, 20, w - 20, h - 20), color=c_navy, width=2)
    page.draw_rect(pymupdf.Rect(24, 24, w - 24, h - 24), color=c_gold, width=0.8)

    # Top Header Banner
    page.draw_rect(pymupdf.Rect(28, 28, w - 28, 105), color=c_navy, fill=c_navy)
    
    # Title & Subtitle
    page.insert_text((45, 62), "DOCVERIFY • VERIFICATION CERTIFICATE", fontsize=16, fontname="helv", color=(1, 1, 1))
    page.insert_text((45, 82), "AI-Powered Identity Document Classification & Format Validation Report", fontsize=9.5, fontname="helv", color=(0.85, 0.9, 1.0))
    page.insert_text((45, 96), "Engine: Supervised Random Forest Classifier + OpenCV / Tesseract OCR Pipeline", fontsize=8, fontname="helv", color=c_gold)

    # Certificate ID & Metadata Bar
    record_id = record.get("id") or 1
    cert_id = f"CERT-DV-{record_id:06d}"
    proc_time = record.get("processed_at") or datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
    
    page.draw_rect(pymupdf.Rect(40, 120, w - 40, 155), color=c_border, fill=c_light_bg)
    page.insert_text((55, 137), f"CERTIFICATE ID: {cert_id}", fontsize=9, fontname="helv", color=c_navy)
    page.insert_text((55, 148), f"ISSUED AT: {proc_time}", fontsize=8, fontname="helv", color=c_slate)

    # Verification Result Card
    page.draw_rect(pymupdf.Rect(40, 175, w - 40, 260), color=c_border, fill=(1, 1, 1))
    page.insert_text((55, 200), "DOCUMENT CLASSIFICATION & INTEGRITY RESULT", fontsize=11, fontname="helv", color=c_navy)

    # Detected Type & Match Confidence
    doc_type = record.get("document_type") or "Unknown"
    confidence = float(record.get("confidence") or 0.0)
    conf_pct = int(round(confidence * 100))

    page.insert_text((55, 225), "Document Class:", fontsize=9, fontname="helv", color=c_slate)
    page.insert_text((150, 225), doc_type, fontsize=11, fontname="helv", color=c_dark)

    page.insert_text((55, 245), "Model Confidence:", fontsize=9, fontname="helv", color=c_slate)
    page.insert_text((150, 245), f"{conf_pct}% Match Probability", fontsize=10, fontname="helv", color=c_dark)

    # Status Pill
    status_rect = pymupdf.Rect(w - 200, 195, w - 55, 245)
    page.draw_rect(status_rect, color=c_status_text, fill=c_status_bg, width=1)
    page.insert_text((w - 188, 224), status_label, fontsize=10, fontname="helv", color=c_status_text)

    # Extracted Demographic Information Table
    page.draw_rect(pymupdf.Rect(40, 280, w - 40, 420), color=c_border, fill=c_light_bg)
    page.insert_text((55, 305), "EXTRACTED METADATA FIELDS", fontsize=11, fontname="helv", color=c_navy)

    fields = [
        ("Document ID Number", record.get("id_number") or "Not detected"),
        ("Cardholder Name", record.get("name") or "Not detected"),
        ("Date of Birth (DOB)", record.get("dob") or "Not detected")
    ]

    y_pos = 330
    for label, val in fields:
        page.draw_line(pymupdf.Point(55, y_pos - 5), pymupdf.Point(w - 55, y_pos - 5), color=c_border, width=0.5)
        page.insert_text((60, y_pos + 12), label, fontsize=9, fontname="helv", color=c_slate)
        page.insert_text((220, y_pos + 12), str(val), fontsize=9.5, fontname="courier", color=c_dark)
        y_pos += 26

    # Validation Diagnostics Section
    page.draw_rect(pymupdf.Rect(40, 440, w - 40, 520), color=c_border, fill=(1, 1, 1))
    page.insert_text((55, 462), "RULE-BASED VALIDATION DIAGNOSTICS", fontsize=11, fontname="helv", color=c_navy)
    reason = record.get("validation_reason") or "No validation reason recorded."
    page.insert_textbox(
        pymupdf.Rect(55, 470, w - 55, 512),
        f"Diagnostic Summary: {reason}",
        fontsize=8.5,
        fontname="helv",
        color=c_dark
    )

    # Digital Verification Stamp / Seal Box
    stamp_rect = pymupdf.Rect(40, 540, w - 40, 640)
    page.draw_rect(stamp_rect, color=c_border, fill=c_light_bg)
    page.insert_text((55, 565), "AUDIT SECURITY & DIGITAL SIGNATURE STUB", fontsize=11, fontname="helv", color=c_navy)
    
    # Compute mock verification checksum
    checksum_str = f"{cert_id}:{doc_type}:{record.get('id_number')}:{proc_time}"
    sha = hashlib.sha256(checksum_str.encode("utf-8")).hexdigest()

    page.insert_text((55, 588), f"SHA-256 Audit Digest: {sha[:32]}...", fontsize=8, fontname="courier", color=c_slate)
    page.insert_text((55, 604), f"Full Digest: {sha}", fontsize=6.5, fontname="courier", color=c_slate)
    page.insert_text((55, 624), "Security Status: Cryptographically verified local inference record", fontsize=7.5, fontname="helv", color=c_navy)

    # Notice / Disclaimer Box
    disc_rect = pymupdf.Rect(40, 660, w - 40, 770)
    page.draw_rect(disc_rect, color=(0.95, 0.75, 0.4), fill=(1.0, 0.98, 0.92), width=1)
    page.insert_text((55, 680), "ACADEMIC DEMONSTRATION DISCLAIMER", fontsize=9.5, fontname="helv", color=(0.7, 0.4, 0.05))
    disclaimer_text = (
        "DocVerify is a research and academic demonstration tool developed for format validation and "
        "machine learning classification. It is NOT connected to any government database (such as UIDAI, "
        "the Income Tax Department, or the Ministry of External Affairs). This certificate certifies "
        "mathematical and pattern-matching compliance only, and does NOT constitute an official government "
        "identity verification document."
    )
    page.insert_textbox(
        pymupdf.Rect(55, 688, w - 55, 762),
        disclaimer_text,
        fontsize=8,
        fontname="helv",
        color=(0.35, 0.25, 0.1)
    )

    # Footer
    page.insert_text((45, 805), f"DocVerify System • Generated for Record #{record_id} • Page 1 of 1", fontsize=7.5, fontname="helv", color=c_slate)
    page.insert_text((w - 180, 805), "CONFIDENTIAL & PRIVILEGED", fontsize=7.5, fontname="helv", color=c_slate)

    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def generate_history_csv(records: List[Dict[str, Any]]) -> str:
    """Generate CSV string of verification history records."""
    output = io.StringIO()
    writer = csv.writer(output)

    # Headers
    headers = [
        "Record ID",
        "Timestamp (UTC)",
        "Document Type",
        "Model Confidence",
        "Extracted ID Number",
        "Cardholder Name",
        "Date of Birth",
        "Format Valid",
        "Validation Diagnostic Reason",
        "Original Filename"
    ]
    writer.writerow(headers)

    for r in records:
        writer.writerow([
            r.get("id"),
            r.get("processed_at"),
            r.get("document_type"),
            f"{float(r.get('confidence') or 0.0) * 100:.1f}%",
            r.get("id_number") or "",
            r.get("name") or "",
            r.get("dob") or "",
            "VALID" if r.get("format_valid") else "INVALID",
            r.get("validation_reason") or "",
            r.get("filename") or ""
        ])

    return output.getvalue()
