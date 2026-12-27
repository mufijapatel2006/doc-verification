import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file if present
load_dotenv()

BASE_DIR = Path(__file__).resolve().parent

class Config:
    """Base application configuration."""
    SECRET_KEY = os.environ.get('SECRET_KEY', 'default-dev-secret-key-replace-in-prod-xyz789')
    
    # Database configuration
    # Default to SQLite database located in instance or project directory
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL',
        f"sqlite:///{BASE_DIR / 'instance' / 'doc_verify.db'}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Uploads and paths
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
    REPORT_FOLDER = os.path.join(BASE_DIR, 'reports')
    DATASET_FOLDER = os.path.join(BASE_DIR, 'datasets')
    ML_FOLDER = os.path.join(BASE_DIR, 'ml')
    
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'pdf'}
    MAX_CONTENT_LENGTH = int(os.environ.get('MAX_CONTENT_LENGTH', 16 * 1024 * 1024)) # 16 MB limit

    # Tesseract OCR Windows binary path override
    TESSERACT_PATH = os.environ.get('TESSERACT_PATH', '')

    # Verification provider: 'mock' or 'authorized'
    VERIFICATION_PROVIDER = os.environ.get('VERIFICATION_PROVIDER', 'mock')

    # Configurable Risk Thresholds (0-100)
    RISK_THRESHOLD_LOW = 20
    RISK_THRESHOLD_MODERATE = 40
    RISK_THRESHOLD_HIGH = 70

    # Auto cleanup of processed uploads (False for demo/review, True for high privacy)
    AUTO_CLEANUP_UPLOADS = False

class DevelopmentConfig(Config):
    DEBUG = True

class ProductionConfig(Config):
    DEBUG = False

class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False

config_by_name = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}
