"""Synthetic dataset generator for document verification.

Programmatically generates ~50 fake document images per class (Aadhaar, PAN, Passport, Driving License)
using Pillow. Creates varied backgrounds, headers, names, DOBs, noise, and valid-format mock ID numbers.
All documents are explicitly watermarked as DEMO/SYNTHETIC.
"""
import os
import sys
import random
from typing import Tuple
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from PIL.PngImagePlugin import PngInfo
import numpy as np

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATASET_DIR = os.path.join(BASE_DIR, "dataset")

CLASSES = ["aadhaar", "pan", "passport", "driving_license"]

FIRST_NAMES = ["AARAV", "PRIYA", "ROHIT", "ANANYA", "VIKRAM", "SNEHA", "AMIT", "POOJA", "RAHUL", "DIVYA", "KARAN", "NEHA"]
LAST_NAMES = ["SHARMA", "VERMA", "PATEL", "DESHMUKH", "SINGH", "GUPTA", "KUMAR", "JOSHI", "REDDY", "NAIR", "MEHTA", "YADAV"]


def random_dob() -> str:
    day = random.randint(1, 28)
    month = random.randint(1, 12)
    year = random.randint(1975, 2003)
    return f"{day:02d}/{month:02d}/{year}"


def random_aadhaar_number() -> str:
    # 12 digits, first digit 2-9, grouped 4-4-4
    first = random.randint(2000, 9999)
    mid = random.randint(1000, 9999)
    last = random.randint(1000, 9999)
    return f"{first} {mid} {last}"


def random_pan_number(last_name_initial: str = "S") -> str:
    # 5 uppercase letters (4th is entity 'P' for person, 5th is surname initial), 4 digits, 1 letter
    letters = "ABCDEFGHJKLMNPQRSTUVWXYZ"
    c1 = random.choice(letters)
    c2 = random.choice(letters)
    c3 = random.choice(letters)
    digits = f"{random.randint(1000, 9999)}"
    last_char = random.choice(letters)
    return f"{c1}{c2}{c3}P{last_name_initial}{digits}{last_char}"


def random_passport_number() -> str:
    # 1 uppercase letter in A-PR-WY + 7 digits
    valid_letters = "ABCEFGHJKLMNPRSTUVWXY"
    char = random.choice(valid_letters)
    digits = f"{random.randint(1000000, 9999999)}"
    return f"{char}{digits}"


def random_dl_number() -> str:
    # State code + 2-digit RTO + 11-digit serial
    states = ["DL", "MH", "KA", "TN", "UP", "GJ", "RJ", "WB"]
    state = random.choice(states)
    rto = f"{random.randint(1, 15):02d}"
    year = f"{random.randint(2010, 2023)}"
    serial = f"{random.randint(1000000, 9999999)}"
    return f"{state}{rto} {year}{serial}"


def add_subtle_noise(image: Image.Image) -> Image.Image:
    """Add subtle digital texture noise to simulate realistic scanned paper."""
    img_np = np.array(image).astype(np.float32)
    noise = np.random.normal(0, random.uniform(1.5, 4.0), img_np.shape)
    noisy = np.clip(img_np + noise, 0, 255).astype(np.uint8)
    return Image.fromarray(noisy)


def generate_aadhaar_card(index: int) -> Tuple[Image.Image, str]:
    w, h = 856, 540
    fname = random.choice(FIRST_NAMES)
    lname = random.choice(LAST_NAMES)
    name = f"{fname} {lname}"
    dob = random_dob()
    id_num = random_aadhaar_number()

    # Aadhaar warm pale background with subtle tint variation
    bg_color = (
        random.randint(245, 252),
        random.randint(245, 252),
        random.randint(235, 245)
    )
    img = Image.new("RGB", (w, h), bg_color)
    draw = ImageDraw.Draw(img)

    # Decorative header
    header_color = (random.randint(180, 210), random.randint(60, 90), random.randint(20, 40))
    draw.rectangle([20, 20, w - 20, 80], fill=header_color)

    # Outer border
    draw.rounded_rectangle([15, 15, w - 15, h - 15], radius=15, outline=(180, 180, 180), width=2)

    # Texts
    draw.text((40, 32), "GOVERNMENT OF INDIA", fill=(255, 255, 255))
    draw.text((40, 52), "UNIQUE IDENTIFICATION AUTHORITY OF INDIA", fill=(240, 240, 240))

    # Photo box
    draw.rounded_rectangle([45, 110, 195, 300], radius=8, fill=(215, 225, 235), outline=(130, 140, 150), width=2)
    draw.ellipse([90, 140, 150, 200], fill=(140, 155, 170))
    draw.pieslice([70, 195, 170, 290], 0, 360, fill=(140, 155, 170))

    # Details
    offset_x = random.randint(225, 245)
    draw.text((offset_x, 115), "Name:", fill=(110, 110, 110))
    draw.text((offset_x, 135), name, fill=(20, 20, 20))

    draw.text((offset_x, 175), "DOB / Date of Birth:", fill=(110, 110, 110))
    draw.text((offset_x, 195), dob, fill=(20, 20, 20))

    gender = "MALE" if fname in ["AARAV", "ROHIT", "VIKRAM", "AMIT", "RAHUL", "KARAN"] else "FEMALE"
    draw.text((offset_x, 230), f"Gender: {gender}", fill=(20, 20, 20))

    # Aadhaar number highlighted
    draw.text((offset_x, 290), "Aadhaar Number:", fill=(160, 50, 30))
    draw.text((offset_x, 315), id_num, fill=(10, 15, 90))

    # Watermark
    draw.text((50, 480), "DEMO / SAMPLE DOCUMENT - NOT A REAL GOVERNMENT ID", fill=(190, 60, 60))

    img = add_subtle_noise(img)

    text_transcript = f"""
GOVERNMENT OF INDIA
UNIQUE IDENTIFICATION AUTHORITY OF INDIA
AADHAAR
Name: {name}
DOB: {dob}
Gender: {gender}
{id_num}
DEMO SAMPLE DOCUMENT NOT A REAL GOVERNMENT ID
    """.strip()

    return img, text_transcript


def generate_pan_card(index: int) -> Tuple[Image.Image, str]:
    w, h = 856, 540
    fname = random.choice(FIRST_NAMES)
    lname = random.choice(LAST_NAMES)
    father_fname = random.choice(FIRST_NAMES)
    name = f"{fname} {lname}"
    father_name = f"{father_fname} {lname}"
    dob = random_dob()
    id_num = random_pan_number(lname[0])

    # PAN pale cyan background
    bg_color = (
        random.randint(225, 240),
        random.randint(240, 250),
        random.randint(245, 255)
    )
    img = Image.new("RGB", (w, h), bg_color)
    draw = ImageDraw.Draw(img)

    # Blue header bar
    header_color = (random.randint(25, 45), random.randint(70, 95), random.randint(130, 160))
    draw.rectangle([20, 20, w - 20, 85], fill=header_color)
    draw.rounded_rectangle([15, 15, w - 15, h - 15], radius=15, outline=(150, 170, 190), width=2)

    # Header text
    draw.text((40, 30), "INCOME TAX DEPARTMENT", fill=(255, 255, 255))
    draw.text((40, 50), "GOVT OF INDIA", fill=(220, 235, 255))
    draw.text((w - 320, 50), "PERMANENT ACCOUNT NUMBER CARD", fill=(240, 245, 255))

    # Photo box
    draw.rounded_rectangle([45, 115, 195, 305], radius=6, fill=(210, 220, 230), outline=(100, 120, 140), width=2)
    draw.ellipse([90, 145, 150, 205], fill=(120, 140, 160))
    draw.pieslice([70, 200, 170, 295], 0, 360, fill=(120, 140, 160))

    # Text details
    offset_x = random.randint(230, 250)
    draw.text((offset_x, 110), "Name:", fill=(100, 100, 100))
    draw.text((offset_x, 130), name, fill=(15, 15, 15))

    draw.text((offset_x, 165), "Father's Name:", fill=(100, 100, 100))
    draw.text((offset_x, 185), father_name, fill=(15, 15, 15))

    draw.text((offset_x, 220), "Date of Birth / DOB:", fill=(100, 100, 100))
    draw.text((offset_x, 240), dob, fill=(15, 15, 15))

    draw.text((offset_x, 285), "Permanent Account Number:", fill=(120, 40, 40))
    draw.text((offset_x, 310), id_num, fill=(10, 20, 100))

    # Watermark
    draw.text((50, 480), "DEMO / SAMPLE DOCUMENT - NOT A REAL GOVERNMENT ID", fill=(190, 60, 60))

    img = add_subtle_noise(img)

    text_transcript = f"""
INCOME TAX DEPARTMENT
GOVT OF INDIA
PERMANENT ACCOUNT NUMBER CARD
Name: {name}
Father's Name: {father_name}
DOB: {dob}
Permanent Account Number: {id_num}
DEMO SAMPLE DOCUMENT NOT A REAL GOVERNMENT ID
    """.strip()

    return img, text_transcript


def generate_passport(index: int) -> Tuple[Image.Image, str]:
    w, h = 856, 540
    fname = random.choice(FIRST_NAMES)
    lname = random.choice(LAST_NAMES)
    name = f"{fname} {lname}"
    dob = random_dob()
    id_num = random_passport_number()

    # Dark blue / navy background page with light tint
    bg_color = (
        random.randint(240, 248),
        random.randint(242, 248),
        random.randint(245, 252)
    )
    img = Image.new("RGB", (w, h), bg_color)
    draw = ImageDraw.Draw(img)

    # Navy top banner
    banner_color = (random.randint(15, 30), random.randint(35, 55), random.randint(80, 110))
    draw.rectangle([20, 20, w - 20, 90], fill=banner_color)
    draw.rounded_rectangle([15, 15, w - 15, h - 15], radius=15, outline=(140, 150, 170), width=2)

    draw.text((40, 32), "REPUBLIC OF INDIA", fill=(255, 215, 0))  # Gold text
    draw.text((40, 55), "PASSPORT / PASSEPORT", fill=(255, 255, 255))

    # Photo box
    draw.rounded_rectangle([45, 120, 200, 310], radius=4, fill=(205, 215, 225), outline=(90, 105, 125), width=2)
    draw.ellipse([95, 150, 150, 210], fill=(110, 130, 150))
    draw.pieslice([75, 205, 170, 300], 0, 360, fill=(110, 130, 150))

    # Details
    offset_x = random.randint(235, 255)
    draw.text((offset_x, 110), "Type / Code / Passport No:", fill=(110, 110, 110))
    draw.text((offset_x, 130), f"P   IND   {id_num}", fill=(15, 15, 80))

    draw.text((offset_x, 165), "Given Name(s) & Surname:", fill=(110, 110, 110))
    draw.text((offset_x, 185), name, fill=(20, 20, 20))

    draw.text((offset_x, 220), "Date of Birth / Nationality:", fill=(110, 110, 110))
    draw.text((offset_x, 240), f"{dob}   INDIAN", fill=(20, 20, 20))

    # Machine Readable Zone (MRZ) simulated text at bottom
    mrz_line1 = f"P<IND{lname}<<{fname}<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<"[:44]
    mrz_line2 = f"{id_num}0IND{dob.replace('/', '')[2:]}5M<<<<<<<<<<<<<<<"[:44]
    draw.rectangle([30, 380, w - 30, 460], fill=(230, 235, 242))
    draw.text((40, 395), mrz_line1, fill=(20, 20, 20))
    draw.text((40, 425), mrz_line2, fill=(20, 20, 20))

    draw.text((50, 490), "DEMO / SAMPLE DOCUMENT - NOT A REAL GOVERNMENT ID", fill=(190, 60, 60))

    img = add_subtle_noise(img)

    text_transcript = f"""
REPUBLIC OF INDIA
PASSPORT
Type: P Country Code: IND Passport No: {id_num}
Name: {name}
Nationality: INDIAN
DOB: {dob}
{mrz_line1}
{mrz_line2}
DEMO SAMPLE DOCUMENT NOT A REAL GOVERNMENT ID
    """.strip()

    return img, text_transcript


def generate_driving_license(index: int) -> Tuple[Image.Image, str]:
    w, h = 856, 540
    fname = random.choice(FIRST_NAMES)
    lname = random.choice(LAST_NAMES)
    name = f"{fname} {lname}"
    dob = random_dob()
    id_num = random_dl_number()

    # DL yellow-cream card background
    bg_color = (
        random.randint(245, 255),
        random.randint(245, 252),
        random.randint(220, 235)
    )
    img = Image.new("RGB", (w, h), bg_color)
    draw = ImageDraw.Draw(img)

    # Top header
    header_color = (random.randint(180, 205), random.randint(130, 160), random.randint(30, 60))
    draw.rectangle([20, 20, w - 20, 85], fill=header_color)
    draw.rounded_rectangle([15, 15, w - 15, h - 15], radius=15, outline=(170, 160, 140), width=2)

    draw.text((40, 30), "UNION OF INDIA", fill=(255, 255, 255))
    draw.text((40, 52), "DRIVING LICENCE / MOTOR VEHICLES DEPARTMENT", fill=(245, 245, 235))

    # Photo box
    draw.rounded_rectangle([45, 115, 195, 305], radius=6, fill=(225, 225, 210), outline=(130, 130, 110), width=2)
    draw.ellipse([90, 145, 150, 205], fill=(140, 140, 120))
    draw.pieslice([70, 200, 170, 295], 0, 360, fill=(140, 140, 120))

    # Details
    offset_x = random.randint(230, 250)
    draw.text((offset_x, 110), "DL No / Driving Licence Number:", fill=(110, 100, 80))
    draw.text((offset_x, 130), id_num, fill=(15, 20, 95))

    draw.text((offset_x, 165), "Holder Name:", fill=(110, 100, 80))
    draw.text((offset_x, 185), name, fill=(20, 20, 20))

    draw.text((offset_x, 220), "Date of Birth / DOB:", fill=(110, 100, 80))
    draw.text((offset_x, 240), dob, fill=(20, 20, 20))

    draw.text((offset_x, 275), "Vehicle Class: LMV / MCWG", fill=(20, 20, 20))

    draw.text((50, 480), "DEMO / SAMPLE DOCUMENT - NOT A REAL GOVERNMENT ID", fill=(190, 60, 60))

    img = add_subtle_noise(img)

    text_transcript = f"""
UNION OF INDIA
DRIVING LICENCE
MOTOR VEHICLES DEPARTMENT
DL No: {id_num}
Name: {name}
DOB: {dob}
Class: LMV MCWG
DEMO SAMPLE DOCUMENT NOT A REAL GOVERNMENT ID
    """.strip()

    return img, text_transcript


def generate_dataset(samples_per_class: int = 50):
    """Generate balanced dataset across all 4 document classes."""
    generators = {
        "aadhaar": generate_aadhaar_card,
        "pan": generate_pan_card,
        "passport": generate_passport,
        "driving_license": generate_driving_license
    }

    print(f"Generating synthetic dataset: {samples_per_class} samples per class across {len(CLASSES)} classes...")

    for class_name, gen_func in generators.items():
        class_dir = os.path.join(DATASET_DIR, class_name)
        os.makedirs(class_dir, exist_ok=True)

        for i in range(samples_per_class):
            img, text = gen_func(i)
            filename_base = f"{class_name}_{i+1:03d}"
            img_path = os.path.join(class_dir, f"{filename_base}.png")
            txt_path = os.path.join(class_dir, f"{filename_base}.txt")

            meta = PngInfo()
            meta.add_text("ocr_text", text)
            img.save(img_path, "PNG", pnginfo=meta)
            with open(txt_path, "w", encoding="utf-8") as f:
                f.write(text)

    total = samples_per_class * len(CLASSES)
    print(f"[OK] Successfully generated {total} synthetic documents in: {DATASET_DIR}")


if __name__ == "__main__":
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 50
    generate_dataset(samples_per_class=count)
