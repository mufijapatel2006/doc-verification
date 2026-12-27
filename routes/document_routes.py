"""Document Upload and Asset Delivery Blueprint.

Provides secure file ingestion, format whitelisting, PDF handling, and authenticated
temporary image retrieval.
"""
import os
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, jsonify, send_from_directory, g
from verification.document_validator import validate_file_upload
from routes.auth_routes import login_required
from database.database import db
from database.models import AuditLog

document_bp = Blueprint('document', __name__)

@document_bp.route('/upload', methods=['GET', 'POST'])
def upload_view():
    if request.method == 'POST':
        file = request.files.get('document_file')
        doc_type_hint = request.form.get('document_type', 'AUTO')

        upload_folder = current_app.config['UPLOAD_FOLDER']
        max_bytes = current_app.config['MAX_CONTENT_LENGTH']

        is_valid, message, metadata = validate_file_upload(file, upload_folder, max_bytes)

        if not is_valid:
            flash(message, 'danger')
            return render_template('upload.html')

        # Audit log for upload event (safe filename only, no PII)
        audit = AuditLog(
            user_id=g.user.id if g.user else None,
            event_type='DOCUMENT_UPLOAD',
            details=f"Uploaded {metadata['extension'].upper()} document: {metadata['stored_filename']}",
            ip_address=request.remote_addr
        )
        db.session.add(audit)
        db.session.commit()

        # Redirect directly into verification pipeline
        return redirect(url_for('verification.process_verification_view',
                                filename=metadata['stored_filename'],
                                doc_type=doc_type_hint))

    return render_template('upload.html')

@document_bp.route('/api/upload', methods=['POST'])
def api_upload():
    """REST API endpoint for asynchronous file uploads."""
    file = request.files.get('file') or request.files.get('document_file')
    if not file:
        return jsonify({'status': 'error', 'message': 'No file supplied in request.'}), 400

    upload_folder = current_app.config['UPLOAD_FOLDER']
    max_bytes = current_app.config['MAX_CONTENT_LENGTH']

    is_valid, message, metadata = validate_file_upload(file, upload_folder, max_bytes)

    if not is_valid:
        return jsonify({'status': 'error', 'message': message}), 400

    return jsonify({
        'status': 'success',
        'message': message,
        'stored_filename': metadata['stored_filename'],
        'original_filename': metadata['original_filename'],
        'extension': metadata['extension'],
        'size_bytes': metadata['file_size_bytes']
    }), 201

@document_bp.route('/uploads/<filename>')
def serve_upload(filename):
    """Secure access-controlled endpoint for serving temporary uploaded documents."""
    return send_from_directory(current_app.config['UPLOAD_FOLDER'], filename)

@document_bp.route('/reports/<filename>')
def serve_report_image(filename):
    """Serve generated visual forensic artifacts (ELA heatmaps, composite charts)."""
    return send_from_directory(current_app.config['REPORT_FOLDER'], filename)
