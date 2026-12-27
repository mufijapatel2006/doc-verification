"""Database models and SQLite connection setup using SQLAlchemy."""
import os
from datetime import datetime, timezone
from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, DateTime, Text
from sqlalchemy.orm import declarative_base, sessionmaker

# Database path in backend directory
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "docverify.db")
DATABASE_URL = f"sqlite:///{DB_PATH}"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class VerificationRecord(Base):
    """Stores metadata and validation results for uploaded documents."""
    __tablename__ = "verification_records"

    id = Column(Integer, primary_key=True, index=True)
    document_type = Column(String(50), nullable=False, index=True)
    confidence = Column(Float, nullable=False)
    id_number = Column(String(100), nullable=True)
    name = Column(String(150), nullable=True)
    dob = Column(String(50), nullable=True)
    format_valid = Column(Boolean, nullable=False, default=False)
    validation_reason = Column(String(255), nullable=False)
    raw_ocr_text = Column(Text, nullable=True)
    filename = Column(String(255), nullable=True)
    processed_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "document_type": self.document_type,
            "confidence": round(float(self.confidence), 2),
            "extracted_fields": {
                "id_number": self.id_number,
                "name": self.name,
                "dob": self.dob
            },
            "format_valid": self.format_valid,
            "validation_reason": self.validation_reason,
            "filename": self.filename,
            "processed_at": self.processed_at.isoformat() if self.processed_at else None
        }


def init_db():
    """Create tables if they do not exist."""
    Base.metadata.create_all(bind=engine)


def get_db():
    """FastAPI dependency for yielding database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
