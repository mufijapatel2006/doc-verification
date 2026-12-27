"""Central Document Verification and Authenticity Detection Engine.

Integrates OCR, Verhoeff/regex format validation, registry cross-verification,
computer vision forensic signals (ELA, noise, edges, copy-move), layout conformity,
QR analysis, and ML classification into a transparent, explainable decision matrix.
"""
import os
import cv2
import numpy as np
from dataclasses import dataclass, asdict
from typing import Dict, Any, Optional, List

from vision.image_quality import assess_image_quality
from vision.ela_analysis import perform_ela_analysis
from vision.noise_analysis import analyze_noise_inconsistency
from vision.edge_analysis import analyze_edge_discontinuities
from vision.pixel_analysis import analyze_pixel_statistics
from vision.tampering_detection import detect_copy_move_forgery
from vision.layout_analysis import analyze_document_layout
from vision.qr_detection import detect_and_decode_qr
from ocr.text_extraction import extract_document_text
from ocr.aadhaar_parser import parse_aadhaar_document
from ocr.pan_parser import parse_pan_document
from ml.feature_extraction import extract_document_features
from ml.predict import get_classifier
from ml.preprocessing import preprocess_document_image
from verification.identity_validator import cross_validate_identity
from verification.mock_verification_api import get_verification_provider
from database.models import VerificationHistory

@dataclass
class VerificationResult:
    document_type: str
    status: str
    risk_level: str
    risk_score: float
    authenticity_score: float
    tampering_score: float
    ocr_confidence: float
    masked_identifier: str
    identifier_hash: Optional[str]
    is_duplicate: bool
    duplicate_count: int
    signals: Dict[str, Any]
    explainability: Dict[str, List[str]]
    composite_report_image: Optional[str]
    disclaimer: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

class DocumentVerificationEngine:
    """Master engine orchestrating multi-level forensic verification."""

    def __init__(self, upload_dir: str, reports_dir: str, provider_mode: str = 'mock'):
        self.upload_dir = upload_dir
        self.reports_dir = reports_dir
        self.provider = get_verification_provider(provider_mode)
        self.classifier = get_classifier()

    def create_composite_report_image(
        self,
        original_img: np.ndarray,
        preprocessed_img: np.ndarray,
        ela_path: Optional[str],
        base_name: str
    ) -> Optional[str]:
        """Generate a 4-panel visual comparison (Original, Preprocessed, ELA Heatmap, Edge Map)."""
        try:
            target_h, target_w = 320, 500
            p1 = cv2.resize(original_img, (target_w, target_h))
            p2 = cv2.resize(cv2.cvtColor(preprocessed_img, cv2.COLOR_GRAY2BGR) if len(preprocessed_img.shape) == 2 else preprocessed_img, (target_w, target_h))

            # Panel 3: ELA
            if ela_path and os.path.exists(ela_path):
                ela_img = cv2.imread(ela_path)
                p3 = cv2.resize(ela_img, (target_w, target_h))
            else:
                p3 = np.zeros((target_h, target_w, 3), dtype=np.uint8)

            # Panel 4: Canny Edge map
            gray = cv2.cvtColor(p1, cv2.COLOR_BGR2GRAY)
            edges = cv2.Canny(gray, 70, 180)
            p4 = cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)

            # Add labels
            font = cv2.FONT_HERSHEY_SIMPLEX
            cv2.putText(p1, "1. Original Input", (15, 25), font, 0.7, (0, 255, 0), 2)
            cv2.putText(p2, "2. Preprocessed / CLAHE", (15, 25), font, 0.7, (0, 255, 0), 2)
            cv2.putText(p3, "3. ELA Compression Heatmap", (15, 25), font, 0.7, (0, 255, 255), 2)
            cv2.putText(p4, "4. Edge Discontinuity Map", (15, 25), font, 0.7, (0, 255, 0), 2)

            # Assemble 2x2 grid
            top_row = np.hstack([p1, p2])
            bot_row = np.hstack([p3, p4])
            grid = np.vstack([top_row, bot_row])

            os.makedirs(self.reports_dir, exist_ok=True)
            report_filename = f"report_vis_{base_name}.jpg"
            report_path = os.path.join(self.reports_dir, report_filename)
            cv2.imwrite(report_path, grid)
            return report_filename
        except Exception:
            return None

    def verify(
        self,
        image_path: str,
        document_type_hint: str = 'AUTO',
        user_id: Optional[int] = None
    ) -> VerificationResult:
        """Run complete 8-tier verification pipeline on uploaded document."""
        base_name = os.path.splitext(os.path.basename(image_path))[0]
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Unable to read document image: {image_path}")

        # 1. Image Quality Assessment
        quality = assess_image_quality(img)

        # 2. Image Preprocessing Pipeline
        prep = preprocess_document_image(img, output_dir=self.reports_dir)

        # 3. Forensic Vision Analysis (ELA, Noise, Edge, Pixel, Copy-Move, Layout, QR)
        ela = perform_ela_analysis(image_path, output_dir=self.reports_dir)
        noise = analyze_noise_inconsistency(img)
        edge = analyze_edge_discontinuities(img)
        pixel = analyze_pixel_statistics(img)
        copy_move = detect_copy_move_forgery(img, output_dir=self.reports_dir)
        layout = analyze_document_layout(img, expected_doc_type=document_type_hint)

        # 4. OCR Text Extraction
        ocr = extract_document_text(img)
        raw_text = ocr.get('raw_text', '')

        # Auto-detect document type if requested
        doc_type = document_type_hint.upper()
        if doc_type == 'AUTO':
            if 'INCOME' in raw_text.upper() or 'PERMANENT' in raw_text.upper() or 'ACCOUNT' in raw_text.upper():
                doc_type = 'PAN'
            elif 'AADHAAR' in raw_text.upper() or 'UNIQUE' in raw_text.upper() or 'UIDAI' in raw_text.upper():
                doc_type = 'AADHAAR'
            else:
                doc_type = 'PAN' # Default

        # 5. Domain-Specific Format & Checksum Parsing
        if doc_type == 'AADHAAR':
            parsed = parse_aadhaar_document(raw_text)
        else:
            parsed = parse_pan_document(raw_text)

        # 6. QR Code Analysis & Cross-Referencing
        qr = detect_and_decode_qr(img, ocr_data=parsed)

        # 7. Identity Registry Verification (Mock / Authorized)
        raw_id = parsed.get('identifier_raw', '')
        reg_response = None
        identity_check = None

        if raw_id:
            if doc_type == 'AADHAAR':
                reg_response = self.provider.verify_aadhaar(raw_id)
            else:
                reg_response = self.provider.verify_pan(raw_id)
            
            identity_check = cross_validate_identity(parsed, reg_response.get('record') if reg_response else None)
        else:
            identity_check = {
                'status': 'NO_IDENTIFIER',
                'is_matched': False,
                'confidence': 0.0,
                'message': 'No valid identifier pattern isolated from document text.'
            }

        # 8. Feature Extraction & Machine Learning Classification
        feature_vec, _ = extract_document_features(image_path, doc_type_hint=doc_type)
        ml_res = self.classifier.predict(feature_vec)

        # 9. Duplicate Document Detection via SHA-256 Hash
        id_hash = parsed.get('identifier_hash')
        is_duplicate = False
        dup_count = 0
        if id_hash:
            existing = VerificationHistory.query.filter_by(identifier_hash=id_hash).all()
            dup_count = len(existing)
            is_duplicate = dup_count > 0

        # 10. Multi-Signal Scoring Engine (Transparent Weights)
        # Component scores (0 - 100):
        # S1: ML Authenticity Probability (weight: 20%)
        # S2: Pixel & Compression Integrity (100 - max(ELA, Noise)) (weight: 20%)
        # S3: Tampering Inverted Score (100 - max(Copy-Move, Edge-Discontinuity)) (weight: 15%)
        # S4: Identifier Format & Checksum Validity (weight: 20%)
        # S5: Mock Registry Alignment (weight: 10%)
        # S6: OCR Confidence & Completeness (weight: 10%)
        # S7: Layout & QR Consistency (weight: 5%)

        s_ml = ml_res['authenticity_score']
        s_pixel = max(0.0, 100.0 - (ela['ela_score'] * 0.6 + noise['noise_score'] * 0.4))
        s_tamper_inv = max(0.0, 100.0 - (copy_move['copy_move_score'] * 0.6 + edge['edge_anomaly_score'] * 0.4))
        s_format = parsed.get('format_score', 50.0)
        s_registry = identity_check.get('confidence', 50.0) if reg_response and reg_response.get('found') else 75.0
        s_ocr = ocr.get('confidence', 70.0)
        s_layout_qr = (layout['layout_score'] * 0.6) + (100.0 if qr['consistency'] != 'DATA_MISMATCH' else 10.0) * 0.4

        authenticity_score = (
            s_ml * 0.20 +
            s_pixel * 0.20 +
            s_tamper_inv * 0.15 +
            s_format * 0.20 +
            s_registry * 0.10 +
            s_ocr * 0.10 +
            s_layout_qr * 0.05
        )
        authenticity_score = max(0.0, min(100.0, authenticity_score))

        # Tampering score: multi-signal ensemble combining ELA, copy-move, edges, and ML
        tampering_score = round(
            ela['ela_score'] * 0.35 +
            copy_move['copy_move_score'] * 0.30 +
            edge['edge_anomaly_score'] * 0.15 +
            ml_res['tampering_probability'] * 0.20,
            1
        )
        tampering_score = min(100.0, max(0.0, tampering_score))

        # Risk Score calculation (0 - 100)
        # Higher tampering, invalid format, or data mismatch inflates risk
        risk_score = round(100.0 - authenticity_score, 1)
        if qr['consistency'] == 'DATA_MISMATCH':
            risk_score = min(100.0, risk_score + 25.0)
        if not parsed.get('is_format_valid', False):
            risk_score = min(100.0, risk_score + 20.0)

        # Risk Level Category
        if risk_score <= 20.0:
            risk_level = 'LOW'
        elif risk_score <= 40.0:
            risk_level = 'MODERATE'
        elif risk_score <= 70.0:
            risk_level = 'HIGH'
        else:
            risk_level = 'VERY HIGH'

        # Final Classification Verdict
        if quality['assessment'] == 'UNUSABLE':
            status = 'UNABLE_TO_VERIFY'
        elif not parsed.get('is_format_valid', False) and parsed.get('identifier_found'):
            status = 'INVALID'
        elif tampering_score >= 45.0 or copy_move['is_copy_move_detected'] or ela['ela_score'] >= 45.0 or ml_res['prediction'] == 'TAMPERED':
            status = 'POSSIBLY_TAMPERED'
        elif risk_score >= 35.0 or qr['consistency'] == 'DATA_MISMATCH' or tampering_score >= 25.0:
            status = 'SUSPICIOUS'
        elif reg_response and reg_response.get('found') and identity_check.get('is_matched') and ml_res['prediction'] == 'AUTHENTIC':
            status = 'VERIFIED'
        else:
            status = 'LIKELY_AUTHENTIC'

        # 11. Explainable AI (XAI) Factors
        why_authentic = []
        potential_concerns = []

        # Positive indicators
        if parsed.get('is_format_valid'):
            why_authentic.append(f"Identifier conforms to official {doc_type} structural specifications.")
        if parsed.get('verhoeff_checksum_valid'):
            why_authentic.append("Mathematical Verhoeff checksum algorithm strictly validated.")
        if parsed.get('surname_rule_matched'):
            why_authentic.append("5th character of PAN aligns with surname initial.")
        if reg_response and reg_response.get('found') and identity_check.get('is_matched'):
            why_authentic.append(f"Matched active record in identity registry ({identity_check.get('name_similarity')}% similarity).")
        if ela['ela_score'] < 30.0:
            why_authentic.append("Error Level Analysis indicates uniform, consistent JPEG compression.")
        if not copy_move['is_copy_move_detected']:
            why_authentic.append("No duplicated feature clusters or copy-move cloning found.")
        if layout['is_standard_id_ratio']:
            why_authentic.append(f"Aspect ratio ({layout['aspect_ratio']}) conforms to standard ID-1 card geometry.")
        if qr['qr_decoded'] and qr['consistency'] != 'DATA_MISMATCH':
            why_authentic.append("Embedded QR code detected and consistent with visual document fields.")
        if ml_res['prediction'] == 'AUTHENTIC':
            why_authentic.append(f"Random Forest ML model classified document as authentic ({ml_res['authenticity_score']}% probability).")

        # Potential concerns
        if quality['is_blurry']:
            potential_concerns.append("Image exhibits optical blur; fine text verification compromised.")
        if quality['glare_ratio'] > 0.05:
            potential_concerns.append("Specular glare/reflection detected across document surface.")
        if ela['ela_score'] >= 45.0:
            potential_concerns.append(f"Elevated ELA variance ({ela['ela_score']:.1f}) detected; possible recompression or pasted region.")
        if copy_move['is_copy_move_detected']:
            potential_concerns.append(f"Copy-move pattern detected: {copy_move['max_vector_cluster']} correlated feature shifts.")
        if edge['has_splice_boundaries']:
            potential_concerns.append("Abrupt rectangular interior boundary lines identified (possible text box splice).")
        if noise['is_inconsistent']:
            potential_concerns.append("Irregular local noise variance detected across document sectors.")
        if qr['consistency'] == 'DATA_MISMATCH':
            potential_concerns.append("Critical mismatch between visual OCR text and embedded QR code payload.")
        if is_duplicate:
            potential_concerns.append(f"Repeated submission: Identifier previously verified in system {dup_count} time(s).")
        if not parsed.get('identifier_found'):
            potential_concerns.append("Could not extract standard government identifier from OCR text.")

        # 12. Create visual composite report image
        composite_img_name = self.create_composite_report_image(
            img,
            prep['enhanced'],
            ela.get('heatmap_path'),
            base_name
        )

        return VerificationResult(
            document_type=doc_type,
            status=status,
            risk_level=risk_level,
            risk_score=round(risk_score, 1),
            authenticity_score=round(authenticity_score, 1),
            tampering_score=round(tampering_score, 1),
            ocr_confidence=round(ocr.get('confidence', 0.0), 1),
            masked_identifier=parsed.get('masked_identifier', 'NOT_FOUND'),
            identifier_hash=id_hash,
            is_duplicate=is_duplicate,
            duplicate_count=dup_count,
            signals={
                'quality': quality,
                'ocr': ocr,
                'parsed': parsed,
                'ela': ela,
                'noise': noise,
                'edge': edge,
                'pixel': pixel,
                'copy_move': copy_move,
                'layout': layout,
                'qr': qr,
                'identity_registry': identity_check,
                'ml': ml_res
            },
            explainability={
                'why_authentic': why_authentic,
                'potential_concerns': potential_concerns
            },
            composite_report_image=composite_img_name,
            disclaimer="This system provides an AI-assisted document authenticity assessment for academic/demo purposes. It is not an official government verification service. Official identity verification must be performed through authorized government channels."
        )
