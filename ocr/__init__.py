"""OCR and Document Parsing package."""
from .text_extraction import extract_document_text, OCREngine
from .aadhaar_parser import parse_aadhaar_document, validate_verhoeff
from .pan_parser import parse_pan_document

__all__ = [
    'extract_document_text',
    'OCREngine',
    'parse_aadhaar_document',
    'validate_verhoeff',
    'parse_pan_document'
]
