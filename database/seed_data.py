"""Database seeding script for initialization and demo data."""
import logging
from .database import db
from .models import User, VerificationHistory

logger = logging.getLogger(__name__)

# Sample mock government verification records for demonstration & matching
MOCK_AADHAAR_REGISTRY = [
    {
        "identifier": "234567890124",
        "name": "ARUN KUMAR SHARMA",
        "dob": "15/08/1990",
        "gender": "Male",
        "address": "124 Civil Lines, New Delhi, 110001",
        "status": "ACTIVE",
        "document_type": "Aadhaar"
    },
    {
        "identifier": "987654321098",
        "name": "PRIYA RAMESH PATEL",
        "dob": "22/11/1994",
        "gender": "Female",
        "address": "45 MG Road, Ahmedabad, 380001",
        "status": "ACTIVE",
        "document_type": "Aadhaar"
    },
    {
        "identifier": "556677889901",
        "name": "RAHUL VIKRAM SINGH",
        "dob": "04/03/1988",
        "gender": "Male",
        "address": "78 Gomti Nagar, Lucknow, 226010",
        "status": "SUSPENDED",
        "document_type": "Aadhaar"
    }
]

MOCK_PAN_REGISTRY = [
    {
        "identifier": "ABCDE1234F",
        "name": "RAJESH KUMAR VERMA",
        "father_name": "SURESH VERMA",
        "dob": "10/05/1985",
        "category": "Individual (P)",
        "status": "ACTIVE_VALID",
        "document_type": "PAN"
    },
    {
        "identifier": "BNZPK4921M",
        "name": "ANANYA SUNIL DESHMUKH",
        "father_name": "SUNIL DESHMUKH",
        "dob": "18/09/1992",
        "category": "Individual (P)",
        "status": "ACTIVE_VALID",
        "document_type": "PAN"
    },
    {
        "identifier": "DELPC5678Q",
        "name": "TECHSOL SOLUTIONS PVT LTD",
        "father_name": "N/A",
        "dob": "12/01/2015",
        "category": "Company (C)",
        "status": "ACTIVE_VALID",
        "document_type": "PAN"
    }
]

def seed_users():
    """Create default administrative and analyst users if they do not exist."""
    admin = User.query.filter_by(username='admin').first()
    if not admin:
        admin = User(
            username='admin',
            email='admin@docverify.local',
            role='admin'
        )
        admin.set_password('Admin@12345')
        db.session.add(admin)
        logger.info("Created default admin user: admin / Admin@12345")

    analyst = User.query.filter_by(username='analyst').first()
    if not analyst:
        analyst = User(
            username='analyst',
            email='analyst@docverify.local',
            role='analyst'
        )
        analyst.set_password('Analyst@123')
        db.session.add(analyst)
        logger.info("Created default analyst user: analyst / Analyst@123")

    db.session.commit()

def seed_all():
    """Initializes tables and seeds initial users."""
    db.create_all()
    seed_users()
