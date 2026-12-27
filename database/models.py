import json
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from .database import db

class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default='analyst', nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    verifications = db.relationship('VerificationHistory', backref='author', lazy='dynamic')

    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'role': self.role,
            'created_at': self.created_at.isoformat()
        }

class VerificationHistory(db.Model):
    __tablename__ = 'verification_history'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    document_type = db.Column(db.String(50), nullable=False, index=True)
    original_filename = db.Column(db.String(255), nullable=False)
    stored_filename = db.Column(db.String(255), nullable=False)
    
    # Masked identifier (e.g. 'XXXX XXXX 1234' or 'ABCDE****F')
    masked_identifier = db.Column(db.String(100), nullable=True)
    # SHA-256 hash of identifier for duplicate detection without exposing raw PII
    identifier_hash = db.Column(db.String(64), nullable=True, index=True)
    
    status = db.Column(db.String(50), nullable=False, index=True) # VERIFIED, LIKELY_AUTHENTIC, etc.
    risk_score = db.Column(db.Float, nullable=False)              # 0 - 100
    authenticity_score = db.Column(db.Float, nullable=False)      # 0 - 100
    tampering_score = db.Column(db.Float, nullable=False)         # 0 - 100
    ocr_confidence = db.Column(db.Float, nullable=True)          # 0 - 100
    
    verification_method = db.Column(db.String(100), default='AI Analysis + Mock API')
    result_summary = db.Column(db.Text, nullable=True)           # JSON structured payload
    report_image_path = db.Column(db.String(255), nullable=True) # ELA/Tampering composite path
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)

    def get_summary_dict(self):
        if self.result_summary:
            try:
                return json.loads(self.result_summary)
            except Exception:
                return {}
        return {}

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'document_type': self.document_type,
            'original_filename': self.original_filename,
            'stored_filename': self.stored_filename,
            'masked_identifier': self.masked_identifier,
            'status': self.status,
            'risk_score': round(self.risk_score, 1),
            'authenticity_score': round(self.authenticity_score, 1),
            'tampering_score': round(self.tampering_score, 1),
            'ocr_confidence': round(self.ocr_confidence, 1) if self.ocr_confidence is not None else None,
            'verification_method': self.verification_method,
            'summary': self.get_summary_dict(),
            'report_image_path': self.report_image_path,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S')
        }

class AuditLog(db.Model):
    __tablename__ = 'audit_logs'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, nullable=True)
    event_type = db.Column(db.String(100), nullable=False) # e.g. 'DOCUMENT_UPLOAD', 'VERIFICATION'
    details = db.Column(db.String(255), nullable=True)     # Safe metadata only, no PII
    ip_address = db.Column(db.String(45), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
