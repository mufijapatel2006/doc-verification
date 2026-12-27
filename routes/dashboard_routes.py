"""Dashboard, Analytics, and Verification History Blueprint.

Provides aggregate statistics, metric visualizations for Chart.js, and audit logs.
"""
from flask import Blueprint, render_template, request, jsonify, g
from database.models import VerificationHistory
from database.database import db

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/')
def index():
    """Public landing page introducing system architecture and features."""
    return render_template('index.html')

@dashboard_bp.route('/dashboard')
def dashboard_view():
    """Main administrative and analyst dashboard view."""
    total_count = VerificationHistory.query.count()
    verified_count = VerificationHistory.query.filter_by(status='VERIFIED').count()
    authentic_count = VerificationHistory.query.filter_by(status='LIKELY_AUTHENTIC').count()
    suspicious_count = VerificationHistory.query.filter_by(status='SUSPICIOUS').count()
    tampered_count = VerificationHistory.query.filter_by(status='POSSIBLY_TAMPERED').count()
    invalid_count = VerificationHistory.query.filter_by(status='INVALID').count()

    recent_scans = VerificationHistory.query.order_by(VerificationHistory.created_at.desc()).limit(8).all()

    stats = {
        'total': total_count,
        'verified': verified_count,
        'authentic': authentic_count,
        'suspicious': suspicious_count,
        'tampered': tampered_count,
        'invalid': invalid_count
    }

    return render_template(
        'dashboard.html',
        stats=stats,
        recent_scans=recent_scans
    )

@dashboard_bp.route('/history')
def history_view():
    """Historical record view with search and status filtering."""
    status_filter = request.args.get('status', '').strip()
    doc_filter = request.args.get('doc_type', '').strip()
    search_query = request.args.get('q', '').strip()

    query = VerificationHistory.query

    if status_filter:
        query = query.filter(VerificationHistory.status == status_filter)
    if doc_filter:
        query = query.filter(VerificationHistory.document_type == doc_filter)
    if search_query:
        query = query.filter(
            (VerificationHistory.masked_identifier.ilike(f"%{search_query}%")) |
            (VerificationHistory.original_filename.ilike(f"%{search_query}%"))
        )

    records = query.order_by(VerificationHistory.created_at.desc()).all()

    return render_template(
        'history.html',
        records=records,
        current_status=status_filter,
        current_doc=doc_filter,
        search_query=search_query
    )

# ----------------- Analytics APIs ----------------- #

@dashboard_bp.route('/api/dashboard', methods=['GET'])
def api_dashboard_data():
    """Returns aggregated metrics formatted for Chart.js dashboards."""
    total = VerificationHistory.query.count()
    verified = VerificationHistory.query.filter_by(status='VERIFIED').count()
    likely = VerificationHistory.query.filter_by(status='LIKELY_AUTHENTIC').count()
    suspicious = VerificationHistory.query.filter_by(status='SUSPICIOUS').count()
    tampered = VerificationHistory.query.filter_by(status='POSSIBLY_TAMPERED').count()
    invalid = VerificationHistory.query.filter_by(status='INVALID').count()
    unverifiable = VerificationHistory.query.filter_by(status='UNABLE_TO_VERIFY').count()

    # Document type distribution
    pan_count = VerificationHistory.query.filter_by(document_type='PAN').count()
    aadhaar_count = VerificationHistory.query.filter_by(document_type='AADHAAR').count()
    other_count = total - (pan_count + aadhaar_count)

    # Risk level distribution
    low_risk = VerificationHistory.query.filter(VerificationHistory.risk_score <= 20).count()
    mod_risk = VerificationHistory.query.filter(
        VerificationHistory.risk_score > 20, VerificationHistory.risk_score <= 40
    ).count()
    high_risk = VerificationHistory.query.filter(
        VerificationHistory.risk_score > 40, VerificationHistory.risk_score <= 70
    ).count()
    very_high_risk = VerificationHistory.query.filter(VerificationHistory.risk_score > 70).count()

    return jsonify({
        'summary': {
            'total': total,
            'verified': verified,
            'likely_authentic': likely,
            'suspicious': suspicious,
            'tampered': tampered,
            'invalid': invalid,
            'unverifiable': unverifiable
        },
        'status_distribution': {
            'labels': ['Verified', 'Likely Authentic', 'Suspicious', 'Tampered', 'Invalid', 'Unverifiable'],
            'data': [verified, likely, suspicious, tampered, invalid, unverifiable]
        },
        'document_types': {
            'labels': ['PAN Card', 'Aadhaar Card', 'Other Certificates'],
            'data': [pan_count, aadhaar_count, max(0, other_count)]
        },
        'risk_distribution': {
            'labels': ['Low (0-20)', 'Moderate (21-40)', 'High (41-70)', 'Very High (71-100)'],
            'data': [low_risk, mod_risk, high_risk, very_high_risk]
        }
    }), 200

@dashboard_bp.route('/api/history', methods=['GET'])
def api_history():
    """Paginated historical verification logs."""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 15, type=int)

    pagination = VerificationHistory.query.order_by(
        VerificationHistory.created_at.desc()
    ).paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        'total': pagination.total,
        'pages': pagination.pages,
        'current_page': pagination.page,
        'items': [item.to_dict() for item in pagination.items]
    }), 200
