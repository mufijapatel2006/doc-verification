"""Verification Pipeline and REST API Blueprint.

Orchestrates multi-signal analysis, records verification history in the database,
and exposes endpoints for UI results and programmatic API consumers.
"""
import os
import json
import logging
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, jsonify, g
from database.database import db
from database.models import VerificationHistory, AuditLog
from verification.verification_engine import DocumentVerificationEngine
from verification.document_validator import validate_file_upload
from ml.predict import get_classifier

logger = logging.getLogger(__name__)

verification_bp = Blueprint('verification', __name__)

def get_engine():
    upload_dir = current_app.config['UPLOAD_FOLDER']
    report_dir = current_app.config['REPORT_FOLDER']
    provider_mode = current_app.config.get('VERIFICATION_PROVIDER', 'mock')
    return DocumentVerificationEngine(upload_dir, report_dir, provider_mode)

@verification_bp.route('/process-verification')
def process_verification_view():
    filename = request.args.get('filename')
    doc_type = request.args.get('doc_type', 'AUTO')

    if not filename:
        flash('No document specified for verification.', 'warning')
        return redirect(url_for('document.upload_view'))

    file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
    if not os.path.exists(file_path):
        # Check datasets/authentic or datasets/tampered for quick academic demo
        import shutil
        dataset_dir = current_app.config['DATASET_FOLDER']
        sample_auth = os.path.join(dataset_dir, 'authentic', filename)
        sample_tamp = os.path.join(dataset_dir, 'tampered', filename)
        if os.path.exists(sample_auth):
            shutil.copy(sample_auth, file_path)
        elif os.path.exists(sample_tamp):
            shutil.copy(sample_tamp, file_path)
        else:
            flash('Document file not found on server.', 'danger')
            return redirect(url_for('document.upload_view'))

    try:
        engine = get_engine()
        user_id = g.user.id if g.user else None
        result = engine.verify(file_path, document_type_hint=doc_type, user_id=user_id)

        # Persist verification history record
        history = VerificationHistory(
            user_id=user_id,
            document_type=result.document_type,
            original_filename=filename,
            stored_filename=filename,
            masked_identifier=result.masked_identifier,
            identifier_hash=result.identifier_hash,
            status=result.status,
            risk_score=result.risk_score,
            authenticity_score=result.authenticity_score,
            tampering_score=result.tampering_score,
            ocr_confidence=result.ocr_confidence,
            verification_method=f"AI Engine ({result.signals['ml']['model_type']})",
            result_summary=json.dumps(result.to_dict()),
            report_image_path=result.composite_report_image
        )
        db.session.add(history)

        # Audit log (safe metadata only)
        audit = AuditLog(
            user_id=user_id,
            event_type='DOCUMENT_VERIFIED',
            details=f"Verified {result.document_type} doc ({result.status}, Risk: {result.risk_score})",
            ip_address=request.remote_addr
        )
        db.session.add(audit)
        db.session.commit()

        return redirect(url_for('verification.result_view', history_id=history.id))

    except Exception as e:
        logger.error(f"Verification pipeline failed: {e}", exc_info=True)
        flash(f"Verification error: {str(e)}", 'danger')
        return redirect(url_for('document.upload_view'))

@verification_bp.route('/result/<int:history_id>')
def result_view(history_id):
    history = VerificationHistory.query.get_or_404(history_id)
    summary_data = history.get_summary_dict()

    return render_template(
        'result.html',
        history=history,
        result=summary_data,
        signals=summary_data.get('signals', {}),
        explainability=summary_data.get('explainability', {})
    )

# ----------------- REST API Endpoints ----------------- #

@verification_bp.route('/api/verify', methods=['POST'])
def api_verify():
    """Programmatic API endpoint to upload and verify a document in a single call."""
    doc_type_hint = request.form.get('document_type', 'AUTO')
    file = request.files.get('file') or request.files.get('document_file')

    # Alternatively check JSON body for existing stored_filename
    if not file and request.is_json:
        data = request.get_json()
        filename = data.get('filename')
        doc_type_hint = data.get('document_type', 'AUTO')
        if filename:
            file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
            if not os.path.exists(file_path):
                return jsonify({'status': 'error', 'message': 'File not found on server.'}), 404
        else:
            return jsonify({'status': 'error', 'message': 'No file or filename provided.'}), 400
    elif file:
        is_valid, msg, metadata = validate_file_upload(
            file,
            current_app.config['UPLOAD_FOLDER'],
            current_app.config['MAX_CONTENT_LENGTH']
        )
        if not is_valid:
            return jsonify({'status': 'error', 'message': msg}), 400
        file_path = metadata['image_path']
        filename = metadata['stored_filename']
    else:
        return jsonify({'status': 'error', 'message': 'No file uploaded.'}), 400

    try:
        engine = get_engine()
        result = engine.verify(file_path, document_type_hint=doc_type_hint)

        history = VerificationHistory(
            user_id=g.user.id if g.user else None,
            document_type=result.document_type,
            original_filename=filename,
            stored_filename=filename,
            masked_identifier=result.masked_identifier,
            identifier_hash=result.identifier_hash,
            status=result.status,
            risk_score=result.risk_score,
            authenticity_score=result.authenticity_score,
            tampering_score=result.tampering_score,
            ocr_confidence=result.ocr_confidence,
            verification_method='AI REST API',
            result_summary=json.dumps(result.to_dict()),
            report_image_path=result.composite_report_image
        )
        db.session.add(history)
        db.session.commit()

        api_response = {
            'verification_id': history.id,
            'document_type': result.document_type,
            'status': result.status,
            'risk_level': result.risk_level,
            'risk_score': result.risk_score,
            'authenticity_score': result.authenticity_score,
            'tampering_score': result.tampering_score,
            'masked_identifier': result.masked_identifier,
            'is_duplicate': result.is_duplicate,
            'ocr': {
                'status': result.signals['ocr']['status'],
                'confidence': result.ocr_confidence
            },
            'identifier_validation': {
                'is_format_valid': result.signals['parsed'].get('is_format_valid', False),
                'checksum_valid': result.signals['parsed'].get('verhoeff_checksum_valid', None)
            },
            'pixel_analysis': {
                'ela_score': result.signals['ela'].get('ela_score', 0.0),
                'noise_score': result.signals['noise'].get('noise_score', 0.0),
                'copy_move_detected': result.signals['copy_move'].get('is_copy_move_detected', False)
            },
            'ml_prediction': {
                'prediction': result.signals['ml']['prediction'],
                'authenticity_score': result.signals['ml']['authenticity_score'],
                'model_type': result.signals['ml']['model_type']
            },
            'explainability': result.explainability,
            'disclaimer': result.disclaimer
        }
        return jsonify(api_response), 200

    except Exception as e:
        logger.error(f"API verification failed: {e}", exc_info=True)
        return jsonify({'status': 'error', 'message': str(e)}), 500

@verification_bp.route('/api/result/<int:history_id>', methods=['GET'])
def api_get_result(history_id):
    history = VerificationHistory.query.get_or_404(history_id)
    return jsonify(history.to_dict()), 200

@verification_bp.route('/api/model-status', methods=['GET'])
def api_model_status():
    classifier = get_classifier()
    model_exists = os.path.exists(classifier.model_path)
    scaler_exists = os.path.exists(classifier.scaler_path)

    importances = {}
    if classifier.model and hasattr(classifier.model, 'feature_importances_'):
        from ml.feature_extraction import FEATURE_NAMES
        for i, name in enumerate(FEATURE_NAMES):
            importances[name] = round(float(classifier.model.feature_importances_[i]), 4)

    return jsonify({
        'model_loaded': classifier.model is not None,
        'model_type': type(classifier.model).__name__ if classifier.model else 'HeuristicFallback',
        'artifacts_exist': model_exists and scaler_exists,
        'model_path': classifier.model_path,
        'scaler_path': classifier.scaler_path,
        'feature_importances': importances
    }), 200

@verification_bp.route('/api/train', methods=['POST'])
def api_train_model():
    """Trigger ML model re-training."""
    try:
        from ml.train_model import train_and_evaluate
        res = train_and_evaluate()
        # Reload classifier
        get_classifier().load_model()
        return jsonify({
            'status': 'success',
            'message': 'Model re-trained and reloaded successfully.',
            'total_samples': res['total_samples']
        }), 200
    except Exception as e:
        logger.error(f"Training failed: {e}", exc_info=True)
        return jsonify({'status': 'error', 'message': str(e)}), 500
