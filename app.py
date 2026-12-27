"""AI-Based Government Document Verification and Authenticity Detection System.

Main Application Factory and Server Entry Point.
"""
import os
import logging
from flask import Flask, render_template, jsonify
from config import config_by_name, BASE_DIR
from database.database import db
from database.seed_data import seed_all
from routes.auth_routes import auth_bp
from routes.document_routes import document_bp
from routes.verification_routes import verification_bp
from routes.dashboard_routes import dashboard_bp

# Configure application logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    handlers=[
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def create_app(config_name: str = 'default') -> Flask:
    """Application factory for configuring Flask app and extensions."""
    app = Flask(__name__)
    
    # Load configuration
    config_obj = config_by_name.get(config_name, config_by_name['default'])
    app.config.from_object(config_obj)

    # Ensure vital directories exist
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(app.config['REPORT_FOLDER'], exist_ok=True)
    os.makedirs(os.path.join(BASE_DIR, 'instance'), exist_ok=True)

    # Initialize SQLAlchemy database
    db.init_app(app)

    # Register Blueprints
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(document_bp)
    app.register_blueprint(verification_bp)

    # Template context processors
    @app.context_processor
    def inject_global_context():
        return {
            'app_name': 'GovDoc Authenticity AI',
            'system_version': '1.0.0-academic',
            'official_disclaimer': 'This system provides an AI-assisted document authenticity assessment for academic/demo purposes. It is not an official government verification service.'
        }

    # Custom Error Handlers (Section 25: friendly errors, no raw stack traces to users)
    @app.errorhandler(400)
    def bad_request_error(e):
        return render_template('error.html', error_code=400, error_title="Bad Request",
                               error_message="The request could not be processed by the server."), 400

    @app.errorhandler(404)
    def not_found_error(e):
        return render_template('error.html', error_code=404, error_title="Page Not Found",
                               error_message="The requested verification record or resource does not exist."), 404

    @app.errorhandler(413)
    def request_entity_too_large_error(e):
        return render_template('error.html', error_code=413, error_title="Document File Too Large",
                               error_message="The uploaded file exceeds the 16 MB limit. Please compress or optimize the file."), 413

    @app.errorhandler(500)
    def internal_server_error(e):
        logger.error(f"Internal server error: {e}", exc_info=True)
        return render_template('error.html', error_code=500, error_title="Internal System Error",
                               error_message="An internal error occurred during forensic processing. Please try again or check the input document."), 500

    # Auto-initialize database tables and seed test data inside app context
    with app.app_context():
        try:
            seed_all()
            logger.info("Database tables initialized and initial records seeded.")
        except Exception as e:
            logger.warning(f"Database initialization warning: {e}")

    return app

if __name__ == '__main__':
    app = create_app(os.environ.get('FLASK_ENV', 'development'))
    logger.info("="*65)
    logger.info(" AI-Based Government Document Verification System Started ")
    logger.info(" Web URL: http://127.0.0.1:5000 ")
    logger.info(" Default Login: admin / Admin@12345 ")
    logger.info("="*65)
    app.run(host='127.0.0.1', port=5000, debug=True)
