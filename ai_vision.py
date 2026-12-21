import re
import cv2
from rapidocr_onnxruntime import RapidOCR

ocr_engine = RapidOCR()

KNOWN_BRANDS = [
    "VODACOM", "M-PESA", "MPESA", "TIGO", "TIGOPESA", "YAS", "MIXX BY YAS",
    "AIRTEL", "AIRTEL MONEY", "HALOTEL", "HALOPESA", "CRDB", "NMB", "NBC",
    "EXIM", "AZAM", "COCA-COLA", "COCA COLA", "PEPSI", "SERENGETI", "KILIMANJARO",
    "CASTLE", "ORYX", "TOTAL", "PUMA", "LAKE OIL", "STAR TIMES", "DSTV", "ZUKU"
]


def analyze_signage_image(image_path: str) -> dict:
    """
    Resizes large smartphone images for fast CPU inference, extracts printed text,
    detects known corporate brands, finds phone numbers, and suggests business details.
    """
    img = cv2.imread(image_path)
    if img is not None and img.shape[1] > 1024:
        scale = 1024.0 / img.shape[1]
        img = cv2.resize(img, (1024, int(img.shape[0] * scale)))
        result, _ = ocr_engine(img)
    else:
        result, _ = ocr_engine(image_path)

    if not result:
        return {
            "detected_text": [],
            "suggested_business_name": None,
            "detected_brand": None,
            "detected_phone_numbers": [],
            "suggested_sign_type": "STANDARD_BOARD",
        }

    extracted_lines = []
    for box, text, confidence in result:
        if float(confidence) < 0.55:
            continue
        box_height = abs(box[2][1] - box[0][1])
        extracted_lines.append((box_height, text.strip()))

    extracted_lines.sort(key=lambda x: x[0], reverse=True)
    ordered_texts = [t[1] for t in extracted_lines]
    full_text_upper = " ".join(ordered_texts).upper()

    # 1. Detect Known Corporate Brands
    detected_brand = None
    for brand in KNOWN_BRANDS:
        if brand in full_text_upper:
            detected_brand = brand
            break

    # 2. Extract Tanzanian Phone Numbers printed on the sign
    phone_matches = re.findall(
        r"(?:\+?255|0)[67]\d[\s\-]?\d{3}[\s\-]?\d{3}", full_text_upper)
    cleaned_phones = [re.sub(r"[\s\-]", "", p) for p in phone_matches]

    # 3. Guess Business Name (Largest prominent text line)
    suggested_business = None
    for line in ordered_texts:
        if len(line) >= 3 and not re.match(r"^[\d\s\+\-]+$", line):
            suggested_business = line.title()
            break

    # 4. Keyword hints for Signage Type
    suggested_type = "STANDARD_BOARD"
    if any(word in full_text_upper for word in ["LED", "DIGITAL", "NEON", "24 HRS", "PHARMACY", "LODGE", "HOTEL"]):
        suggested_type = "ILLUMINATED"

    return {
        "detected_text": ordered_texts[:10],
        "suggested_business_name": suggested_business,
        "detected_brand": detected_brand,
        "detected_phone_numbers": list(set(cleaned_phones)),
        "suggested_sign_type": suggested_type,
    }
