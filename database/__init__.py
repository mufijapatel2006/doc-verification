"""Database package for AI-Based Government Document Verification System."""
from .database import db
from .models import User, VerificationHistory, AuditLog

__all__ = ['db', 'User', 'VerificationHistory', 'AuditLog']
