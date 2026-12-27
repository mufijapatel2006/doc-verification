"""Verification Provider Interface and Mock Government Registry Module.

Provides an architectural abstraction layer cleanly separating Document Authenticity Detection
from Official Identity Verification, allowing mock records for academic demonstration and
seamless future integration with authorized UIDAI/NSDL sandbox APIs.
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import logging

from database.seed_data import MOCK_AADHAAR_REGISTRY, MOCK_PAN_REGISTRY

logger = logging.getLogger(__name__)

class BaseVerificationProvider(ABC):
    """Abstract Base Class for government document identity verification providers."""

    @abstractmethod
    def verify_aadhaar(self, identifier: str) -> Dict[str, Any]:
        """Verify Aadhaar number against identity registry."""
        pass

    @abstractmethod
    def verify_pan(self, identifier: str) -> Dict[str, Any]:
        """Verify PAN against income tax identity registry."""
        pass

class MockVerificationProvider(BaseVerificationProvider):
    """Mock verification provider for academic demonstration and testing."""

    def __init__(self):
        self.aadhaar_db = {rec['identifier'].replace(' ', ''): rec for rec in MOCK_AADHAAR_REGISTRY}
        self.pan_db = {rec['identifier'].upper(): rec for rec in MOCK_PAN_REGISTRY}

    def verify_aadhaar(self, identifier: str) -> Dict[str, Any]:
        clean_id = identifier.replace(' ', '').strip()
        record = self.aadhaar_db.get(clean_id)

        if record:
            return {
                'provider': 'Mock Aadhaar Registry (Demo Mode)',
                'found': True,
                'status': record.get('status', 'ACTIVE'),
                'record': record,
                'message': f"Identifier found in mock database with status: {record.get('status')}"
            }
        
        return {
            'provider': 'Mock Aadhaar Registry (Demo Mode)',
            'found': False,
            'status': 'NOT_FOUND',
            'record': None,
            'message': "Identifier not found in mock demonstration registry."
        }

    def verify_pan(self, identifier: str) -> Dict[str, Any]:
        clean_pan = identifier.upper().strip()
        record = self.pan_db.get(clean_pan)

        if record:
            return {
                'provider': 'Mock Income Tax PAN Registry (Demo Mode)',
                'found': True,
                'status': record.get('status', 'ACTIVE_VALID'),
                'record': record,
                'message': f"PAN found in mock database with status: {record.get('status')}"
            }

        return {
            'provider': 'Mock Income Tax PAN Registry (Demo Mode)',
            'found': False,
            'status': 'NOT_FOUND',
            'record': None,
            'message': "PAN not found in mock demonstration registry."
        }

class AuthorizedSandboxVerificationProvider(BaseVerificationProvider):
    """Production-ready integration stub for officially authorized verification endpoints.

    In production with valid regulatory licensing and API credentials, this class
    connects to authorized NSDL, UIDAI, or Digilocker API gateways.
    """

    def __init__(self, api_key: Optional[str] = None, endpoint_url: Optional[str] = None):
        self.api_key = api_key
        self.endpoint_url = endpoint_url

    def verify_aadhaar(self, identifier: str) -> Dict[str, Any]:
        logger.info("Authorized Aadhaar API gateway invoked (Requires enterprise client credentials).")
        return {
            'provider': 'Authorized UIDAI Gateway (Production Sandbox)',
            'found': False,
            'status': 'API_CREDENTIALS_REQUIRED',
            'record': None,
            'message': 'Official verification requires authorized UIDAI OTP/Biometric enterprise license.'
        }

    def verify_pan(self, identifier: str) -> Dict[str, Any]:
        logger.info("Authorized NSDL/Income Tax API gateway invoked.")
        return {
            'provider': 'Authorized NSDL Gateway (Production Sandbox)',
            'found': False,
            'status': 'API_CREDENTIALS_REQUIRED',
            'record': None,
            'message': 'Official PAN verification requires authorized NSDL/UTIITSL business API keys.'
        }

def get_verification_provider(provider_type: str = 'mock') -> BaseVerificationProvider:
    """Factory function to instantiate the active verification provider."""
    if provider_type.lower() == 'authorized':
        return AuthorizedSandboxVerificationProvider()
    return MockVerificationProvider()
