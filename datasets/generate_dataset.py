"""Synthetic Dataset Generation Utility.

Generates watermarked synthetic demo government documents (Aadhaar and PAN style)
and corresponding controlled tampered variants for ML model training and testing.

All generated documents clearly include the disclaimer watermark:
"SAMPLE / DEMO / NOT A REAL GOVERNMENT DOCUMENT"
"""
import os
import sys
import random
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

DATASET_DIR = os.path.join(BASE_DIR, 'datasets')
AUTHENTIC_DIR = os.path.join(DATASET_DIR, 'authentic')
TAMPERED_DIR = os.path.join(DATASET_DIR, 'tampered')

SAMPLE_NAMES = [
    ("RAJESH", "KUMAR", "VERMA", "SURESH VERMA"),
    ("PRIYA", "RAMESH", "PATEL", "RAMESH PATEL"),
    ("ARUN", "KUMAR", "SHARMA", "MAHESH SHARMA"),
    ("ANANYA", "SUNIL", "DESHMUKH", "SUNIL DESHMUKH"),
    ("VIKRAM", "DEV", "SINGH", "RANVEER SINGH"),
    ("SNEHA", "ANIL", "GUPTA", "ANIL GUPTA"),
    ("AMIT", "PRASAD", "ROY", "PRASAD ROY"),
    ("DEEPAK", "MOHAN", "JOSHI", "MOHAN JOSHI"),
    ("POOJA", "RAKESH", "NAIR", "RAKESH NAIR"),
    ("SANJAY", "OMPRAKASH", "TIWARI", "OMPRAKASH TIWARI")
]

def create_base_id_card(
    doc_type: str,
    first_name: str,
    middle_name: str,
    last_name: str,
    father_name: str,
    dob_str: str,
    identifier: str
) -> np.ndarray:
    """Create a synthetic ID card image conforming to ID-1 dimensions (856x540)."""
    w, h = 856, 540
    # Create soft gradient background
    base = np.zeros((h, w, 3), dtype=np.uint8)
    if doc_type == 'PAN':
        # Blueish header gradient
        for y in range(h):
            factor = y / float(h)
            base[y, :] = [
                int(240 - factor * 25), # B
                int(245 - factor * 20), # G
                int(250 - factor * 15)  # R
            ]
    else:
        # Aadhaar style: warm pale background
        for y in range(h):
            factor = y / float(h)
            base[y, :] = [
                int(235 - factor * 15),
                int(245 - factor * 10),
                int(250 - factor * 5)
            ]

    # Convert to PIL for anti-aliased text rendering
    img_pil = Image.fromarray(cv2.cvtColor(base, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(img_pil)

    # Outer security border
    draw.rounded_rectangle([15, 15, w - 15, h - 15], radius=18, outline=(140, 160, 180), width=3)
    draw.rectangle([25, 25, w - 25, 80], fill=(35, 75, 130) if doc_type == 'PAN' else (180, 85, 30))

    # Header text
    header_title = "INCOME TAX DEPARTMENT - GOVT OF INDIA" if doc_type == 'PAN' else "UNIQUE IDENTIFICATION AUTHORITY OF INDIA"
    sub_title = "PERMANENT ACCOUNT NUMBER CARD" if doc_type == 'PAN' else "AADHAAR - PROOF OF IDENTITY"
    draw.text((45, 33), header_title, fill=(255, 255, 255))
    draw.text((45, 55), sub_title, fill=(230, 240, 255))

    # Candidate photo placeholder box
    photo_box = [45, 120, 205, 320]
    draw.rounded_rectangle(photo_box, radius=8, fill=(200, 210, 220), outline=(100, 120, 140), width=2)
    # Simple avatar silhouette
    draw.ellipse([95, 150, 155, 210], fill=(130, 145, 160))
    draw.pieslice([75, 205, 175, 305], 0, 360, fill=(130, 145, 160))

    # Details text
    full_name = f"{first_name} {middle_name} {last_name}".strip()
    x_text = 235
    if doc_type == 'PAN':
        draw.text((x_text, 115), "Name / Name:", fill=(100, 100, 100))
        draw.text((x_text, 135), full_name, fill=(20, 20, 20))

        draw.text((x_text, 175), "Father's Name / Father's Name:", fill=(100, 100, 100))
        draw.text((x_text, 195), father_name, fill=(20, 20, 20))

        draw.text((x_text, 235), "Date of Birth / DOB:", fill=(100, 100, 100))
        draw.text((x_text, 255), dob_str, fill=(20, 20, 20))

        draw.text((x_text, 305), "Permanent Account Number:", fill=(120, 40, 40))
        draw.text((x_text, 330), identifier, fill=(10, 10, 80))
    else:
        draw.text((x_text, 120), "To:", fill=(100, 100, 100))
        draw.text((x_text, 140), full_name, fill=(20, 20, 20))

        draw.text((x_text, 180), "DOB / Date of Birth:", fill=(100, 100, 100))
        draw.text((x_text, 200), dob_str, fill=(20, 20, 20))

        gender = "Male" if "KUMAR" in middle_name or "DEV" in middle_name or "PRASAD" in middle_name else "Female"
        draw.text((x_text, 235), f"Gender: {gender}", fill=(20, 20, 20))

        draw.text((x_text, 305), "Aadhaar Number:", fill=(140, 40, 20))
        formatted_aadhaar = f"{identifier[:4]} {identifier[4:8]} {identifier[8:]}"
        draw.text((x_text, 330), formatted_aadhaar, fill=(10, 10, 80))

    # Mock QR Code Box
    qr_box = [w - 180, 120, w - 45, 255]
    draw.rectangle(qr_box, fill=(255, 255, 255), outline=(60, 60, 60), width=2)
    # Generate simple mock QR matrix pattern
    for r in range(12):
        for c in range(12):
            if (r in (0, 1, 10, 11) and c in (0, 1, 10, 11)) or ((r * c + r) % 3 == 0):
                draw.rectangle([w - 170 + c * 10, 130 + r * 10, w - 162 + c * 10, 138 + r * 10], fill=(0, 0, 0))

    # Prominent Academic / Demo Disclaimer Watermark
    draw.text((70, 460), "SAMPLE / DEMO / NOT A REAL GOVERNMENT DOCUMENT", fill=(180, 50, 50))
    draw.text((70, 485), "FOR ACADEMIC RESEARCH AND TAMPERING DETECTION BENCHMARK ONLY", fill=(100, 100, 100))

    # Convert back to OpenCV BGR
    img_bgr = cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)

    # Add subtle realistic natural paper texture / noise
    noise = np.random.normal(0, 2.5, img_bgr.shape).astype(np.float32)
    textured = np.clip(img_bgr.astype(np.float32) + noise, 0, 255).astype(np.uint8)

    return textured

def generate_random_pan(surname_char: str = 'V') -> str:
    """Generate syntactically valid PAN format string."""
    chars = "ABCDEFGHJKLMNPQRSTUVWXYZ"
    first3 = "".join(random.choices(chars, k=3))
    digits = f"{random.randint(1000, 9999)}"
    last_char = random.choice(chars)
    return f"{first3}P{surname_char}{digits}{last_char}"

def generate_random_aadhaar() -> str:
    """Generate valid 12-digit Aadhaar number with valid Verhoeff checksum."""
    from ocr.aadhaar_parser import VERHOEFF_D, VERHOEFF_P, VERHOEFF_INV
    # Generate first 11 digits starting with 2-9
    first11 = str(random.randint(2, 9)) + "".join([str(random.randint(0, 9)) for _ in range(10)])
    
    # Calculate check digit using Verhoeff
    c = 0
    # Process from right to left
    for i, digit in enumerate(reversed(first11)):
        c = VERHOEFF_D[c][VERHOEFF_P[(i + 1) % 8][int(digit)]]
    check_digit = str(VERHOEFF_INV[c])
    return first11 + check_digit

def apply_tampering(image: np.ndarray, tamper_type: str) -> np.ndarray:
    """Apply specific controlled digital forgery operation."""
    tampered = image.copy()
    h, w = tampered.shape[:2]

    if tamper_type == 'text_replacement':
        # Digital text box pasted over name or DOB with mismatched color/anti-aliasing
        x, y, bw, bh = 235, 130, 280, 30
        cv2.rectangle(tampered, (x, y), (x + bw, y + bh), (250, 250, 250), -1)
        cv2.putText(tampered, "FAKE NAME MODIFIED", (x + 5, y + 22), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)

    elif tamper_type == 'copy_move':
        # Copy-paste photo emblem or signature to another region
        src_patch = tampered[120:220, 45:145].copy()
        # Paste into another location
        tampered[280:380, 450:550] = src_patch

    elif tamper_type == 'abrupt_box_edge':
        # Paste a rectangle with harsh discontinuous rectangular border
        x, y, bw, bh = 230, 320, 250, 45
        cv2.rectangle(tampered, (x, y), (x + bw, y + bh), (255, 255, 240), -1)
        cv2.rectangle(tampered, (x, y), (x + bw, y + bh), (40, 40, 40), 2)
        cv2.putText(tampered, "ALTERED-NUM-999", (x + 10, y + 32), cv2.FONT_HERSHEY_DUPLEX, 0.7, (180, 0, 0), 2)

    elif tamper_type == 'recompression_anomaly':
        # Recompress a localized patch at ultra-low quality creating strong ELA anomaly
        patch = tampered[100:260, 220:450]
        encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 15]
        _, enc = cv2.imencode('.jpg', patch, encode_param)
        dec = cv2.imdecode(enc, 1)
        tampered[100:260, 220:450] = dec

    elif tamper_type == 'digital_whiteout':
        # Unnaturally smooth patch (cloned/erased texture)
        tampered[170:220, 230:460] = (245, 248, 250)

    elif tamper_type == 'localized_blur':
        # Heavy Gaussian blur over identifier
        patch = tampered[310:370, 230:520]
        blurred = cv2.GaussianBlur(patch, (25, 25), 0)
        tampered[310:370, 230:520] = blurred

    elif tamper_type == 'noise_injection':
        # Inject artificial high-frequency noise in text zone
        patch = tampered[120:250, 230:450].astype(np.float32)
        noise = np.random.normal(0, 35.0, patch.shape)
        tampered[120:250, 230:450] = np.clip(patch + noise, 0, 255).astype(np.uint8)

    else:
        # Default text modification
        cv2.putText(tampered, "MODIFIED_SIG", (300, 400), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 2)

    return tampered

def generate_complete_dataset(num_samples_per_class: int = 30):
    """Generate balanced dataset of authentic and tampered demo documents."""
    os.makedirs(AUTHENTIC_DIR, exist_ok=True)
    os.makedirs(TAMPERED_DIR, exist_ok=True)

    tamper_types = [
        'text_replacement',
        'copy_move',
        'abrupt_box_edge',
        'recompression_anomaly',
        'digital_whiteout',
        'localized_blur',
        'noise_injection'
    ]

    print(f"Generating {num_samples_per_class} authentic and {num_samples_per_class} tampered synthetic documents...")

    for i in range(num_samples_per_class):
        first, middle, last, father = random.choice(SAMPLE_NAMES)
        doc_type = 'PAN' if (i % 2 == 0) else 'Aadhaar'
        dob = f"{random.randint(10, 28):02d}/{random.randint(1, 12):02d}/{random.randint(1975, 2002)}"

        if doc_type == 'PAN':
            identifier = generate_random_pan(last[0].upper())
        else:
            identifier = generate_random_aadhaar()

        auth_img = create_base_id_card(
            doc_type=doc_type,
            first_name=first,
            middle_name=middle,
            last_name=last,
            father_name=father,
            dob_str=dob,
            identifier=identifier
        )

        # Save authentic sample
        auth_filename = f"auth_{doc_type.lower()}_{i+1:03d}.jpg"
        auth_path = os.path.join(AUTHENTIC_DIR, auth_filename)
        cv2.imwrite(auth_path, auth_img, [int(cv2.IMWRITE_JPEG_QUALITY), 95])

        # Create tampered variant
        tamper_op = tamper_types[i % len(tamper_types)]
        tamp_img = apply_tampering(auth_img, tamper_op)

        tamp_filename = f"tampered_{doc_type.lower()}_{tamper_op}_{i+1:03d}.jpg"
        tamp_path = os.path.join(TAMPERED_DIR, tamp_filename)
        cv2.imwrite(tamp_path, tamp_img, [int(cv2.IMWRITE_JPEG_QUALITY), 95])

    print(f"[OK] Generated {num_samples_per_class * 2} documents in {DATASET_DIR}")

if __name__ == '__main__':
    generate_complete_dataset(num_samples_per_class=35)
