"""Routes package for application blueprints."""
from .auth_routes import auth_bp
from .document_routes import document_bp
from .verification_routes import verification_bp
from .dashboard_routes import dashboard_bp

__all__ = ['auth_bp', 'document_bp', 'verification_bp', 'dashboard_bp']
