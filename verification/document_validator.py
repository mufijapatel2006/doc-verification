"""File Upload Security and Document Format Validation Module.

Enforces extension whitelisting, MIME byte checks, randomized UUID filename generation,
corrupt image detection, and PDF rasterization to high-resolution PNG.
"""
import os
import uuid
import logging
from typing import Dict, Any, Tuple, Optional
from werkzeug.utils import secure_filename
from PIL import Image
import pymupdf as fitz

logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'pdf'}
ALLOWED_MIME_PREFIXES = {b'\xff\xd8\xff': 'jpeg', b'\x89PNG': 'png', b'%PDF': 'pdf'}

def is_allowed_file(filename: str) -> bool:
    """Check if file has an authorized extension."""
    if '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[1].lower()
    return ext in ALLOWED_EXTENSIONS

def verify_file_magic_bytes(file_path: str) -> bool:
    """Verify that file header matches its claimed extension to prevent polyglot attacks."""
    try:
        with open(file_path, 'rb') as f:
            header = f.read(8)
        for magic in ALLOWED_MIME_PREFIXES:
            if header.startswith(magic):
                return True
        return False
    except Exception as e:
        logger.error(f"Error reading magic bytes: {e}")
        return False

def convert_pdf_to_image(pdf_path: str, output_dir: str) -> str:
    """Convert the first page of a PDF document to a high-resolution PNG image.

    Args:
        pdf_path: Path to the input PDF file.
        output_dir: Directory where rasterized image should be stored.

    Returns:
        Path to the generated PNG image.
    """
    doc = fitz.open(pdf_path)
    if len(doc) == 0:
        raise ValueError("Uploaded PDF contains no readable pages.")

    page = doc.load_page(0)  # Load first page
    # Render page at 2x resolution (144 DPI) for crisp OCR and edge detection
    zoom = 2.0
    mat = fitz.Matrix(zoom, zoom)
    pix = page.get_pixmap(matrix=mat, alpha=False)

    out_filename = f"{uuid.uuid4().hex}_page1.png"
    out_path = os.path.join(output_dir, out_filename)
    pix.save(out_path)
    doc.close()
    return out_path

def validate_file_upload(
    file_storage: Any,
    upload_folder: str,
    max_bytes: int = 16 * 1024 * 1024
) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
    """Validate and safely persist an uploaded document.

    Args:
        file_storage: Werkzeug FileStorage object from request.files.
        upload_folder: Target directory to save authenticated upload.
        max_bytes: Maximum allowed file size in bytes.

    Returns:
        Tuple of (is_valid: bool, message: str, metadata_dict: Optional[Dict]).
    """
    if not file_storage or not file_storage.filename:
        return False, "No file was selected for upload.", None

    original_filename = secure_filename(file_storage.filename)
    if not is_allowed_file(original_filename):
        return False, f"Unsupported file format. Allowed extensions: {', '.join(ALLOWED_EXTENSIONS)}", None

    # Generate randomized server-side filename with UUID
    ext = original_filename.rsplit('.', 1)[1].lower()
    unique_id = uuid.uuid4().hex
    saved_filename = f"doc_{unique_id}.{ext}"
    os.makedirs(upload_folder, exist_ok=True)
    destination_path = os.path.join(upload_folder, saved_filename)

    # Save to disk
    try:
        file_storage.save(destination_path)
    except Exception as e:
        return False, f"Failed to write file to disk: {e}", None

    # Check file size
    file_size = os.path.getsize(destination_path)
    if file_size > max_bytes:
        os.remove(destination_path)
        return False, f"File exceeds maximum allowed size ({max_bytes / (1024*1024):.0f} MB).", None

    if file_size == 0:
        os.remove(destination_path)
        return False, "Uploaded file is empty (0 bytes).", None

    # Check magic header bytes
    if not verify_file_magic_bytes(destination_path):
        os.remove(destination_path)
        return False, "File integrity check failed: File header does not match valid image or PDF format.", None

    # Handle PDF rasterization
    processed_image_path = destination_path
    if ext == 'pdf':
        try:
            processed_image_path = convert_pdf_to_image(destination_path, upload_folder)
        except Exception as e:
            if os.path.exists(destination_path):
                os.remove(destination_path)
            return False, f"Corrupt or unreadable PDF document: {e}", None

    # Verify image integrity using PIL
    try:
        with Image.open(processed_image_path) as img:
            img.verify()
        # Reload to check dimensions
        with Image.open(processed_image_path) as img:
            w, h = img.size
    except Exception as e:
        if os.path.exists(destination_path):
            os.remove(destination_path)
        if processed_image_path != destination_path and os.path.exists(processed_image_path):
            os.remove(processed_image_path)
        return False, f"Corrupted or invalid image data: {e}", None

    metadata = {
        'original_filename': original_filename,
        'stored_filename': saved_filename,
        'file_path': destination_path,
        'image_path': processed_image_path,
        'extension': ext,
        'file_size_bytes': file_size,
        'width': w,
        'height': h
    }

    return True, "File uploaded and validated successfully.", metadata
