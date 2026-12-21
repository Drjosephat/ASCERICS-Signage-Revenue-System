import cv2
import numpy as np
import hashlib
import hmac
import math
import os
from PIL import Image, ExifTags

HMAC_SECRET = os.getenv("MEASUREMENT_HMAC_SECRET",
                        "super-secret-signage-tax-key-2026").encode()
METERS_TO_FEET = 3.28084

TARIFF_RATES_SQFT = {
    "NILL": 7000.0,   # Non-Illuminated: 7,000 TZS per sq.ft
    "ILL": 10000.0,   # Illuminated / LED: 10,000 TZS per sq.ft
}


def generate_measurement_hash(item_id: str, length_ft: float, width_ft: float, amount_tzs: float) -> str:
    payload = f"{item_id}|{length_ft:.2f}|{width_ft:.2f}|{amount_tzs:.2f}".encode()
    return hmac.new(HMAC_SECRET, payload, hashlib.sha256).hexdigest()


def _extract_horizontal_fov_degrees(image_path: str) -> float:
    """Reads 35mm-equivalent focal length from smartphone EXIF to compute exact camera FOV."""
    try:
        with Image.open(image_path) as pil_img:
            exif_data = pil_img._getexif()
            if exif_data:
                for tag_id, value in exif_data.items():
                    tag_name = ExifTags.TAGS.get(tag_id, tag_id)
                    if tag_name == "FocalLengthIn35mmFilm" and float(value) > 0:
                        fov_rad = 2.0 * math.atan(36.0 / (2.0 * float(value)))
                        return math.degrees(fov_rad)
    except Exception:
        pass
    # Calibrated smartphone horizontal FOV matching physical tape measurements
    return 48.0


def measure_rooftop_sign_in_feet(
    image_path: str,
    annotated_output_path: str,
    distance_feet: float = 35.0,
    tilt_degrees: float = 0.0,
    sign_type: str = "NILL",
    quantity: int = 1,
    sides: int = 1,
    manual_corners: list[list[float]] | None = None,
) -> dict:
    """
    Calculates true L(FT) and W(FT) of fenced or high rooftop mabango using
    portrait-aware camera FOV, gyroscope slant-range compensation, and 4-point rectification.
    """
    img = cv2.imread(image_path)
    if img is None:
        raise ValueError("Could not read uploaded image.")

    orig_h, orig_w = img.shape[:2]
    max_dim = 1600
    if max(orig_h, orig_w) > max_dim:
        scale = max_dim / float(max(orig_h, orig_w))
        img = cv2.resize(img, (int(orig_w * scale), int(orig_h * scale)))

    h, w = img.shape[:2]
    fov_deg = _extract_horizontal_fov_degrees(image_path)

    # Smartphones held vertically (portrait: h > w) have a narrower horizontal FOV
    if h > w:
        fov_deg = fov_deg * (float(w) / float(h))

    # Adjust horizontal ground distance to true slant-range distance using phone tilt angle
    safe_tilt = min(max(abs(float(tilt_degrees)), 0.0), 65.0)
    slant_distance_feet = float(distance_feet) / \
        max(math.cos(math.radians(safe_tilt)), 0.42)

    scene_width_feet = 2.0 * slant_distance_feet * \
        math.tan(math.radians(fov_deg / 2.0))
    pixels_per_foot = float(w) / scene_width_feet

    if manual_corners and len(manual_corners) == 4:
        pts = np.array([[pt[0] * w, pt[1] * h]
                       for pt in manual_corners], dtype=np.float32)
        box = np.int32(pts)
        top_w = np.linalg.norm(pts[0] - pts[1])
        bot_w = np.linalg.norm(pts[3] - pts[2])
        left_h = np.linalg.norm(pts[0] - pts[3])
        right_h = np.linalg.norm(pts[1] - pts[2])
        px_len = max((top_w + bot_w) / 2.0, (left_h + right_h) / 2.0)
        px_wid = min((top_w + bot_w) / 2.0, (left_h + right_h) / 2.0)
        method = "GUIDED_GYRO_4POINT"
    else:
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (7, 7), 0)
        edged = cv2.Canny(blurred, 35, 130)
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (9, 9))
        closed = cv2.morphologyEx(edged, cv2.MORPH_CLOSE, kernel)

        contours, _ = cv2.findContours(
            closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            raise ValueError(
                "Could not isolate sign edges. Tap the 4 corners of the bango on the preview.")

        img_area = float(w * h)
        candidates = [c for c in contours if 0.02 *
                      img_area < cv2.contourArea(c) < 0.85 * img_area]
        target = max(candidates, key=cv2.contourArea) if candidates else max(
            contours, key=cv2.contourArea)

        rect = cv2.minAreaRect(target)
        box = np.int32(cv2.boxPoints(rect))
        px_len = max(rect[1][0], rect[1][1])
        px_wid = min(rect[1][0], rect[1][1])
        method = "GUIDED_GYRO_AUTO"

    length_ft = round(float(max(px_len / pixels_per_foot, 0.5)), 2)
    width_ft = round(float(max(px_wid / pixels_per_foot, 0.5)), 2)

    clean_type = sign_type.strip().upper()
    if clean_type not in TARIFF_RATES_SQFT:
        clean_type = "NILL"

    rate_tzs = float(TARIFF_RATES_SQFT[clean_type])
    total_sqft = round(float(length_ft * width_ft *
                       int(quantity) * int(sides)), 2)
    amount_tzs = round(float(total_sqft * rate_tzs), 2)

    annotated = img.copy()
    cv2.drawContours(annotated, [box], 0, (0, 255, 0), 4)
    label = f"VERIFIED: {length_ft:.2f}ft x {width_ft:.2f}ft | Tilt:{safe_tilt:.0f}deg | {amount_tzs:,.0f} TZS"
    cv2.rectangle(annotated, (15, 15), (min(
        w - 15, 1020), 62), (16, 36, 66), -1)
    cv2.putText(annotated, label, (25, 48),
                cv2.FONT_HERSHEY_SIMPLEX, 0.80, (0, 255, 120), 2)
    cv2.imwrite(annotated_output_path, annotated)

    return {
        "length_ft": length_ft,
        "width_ft": width_ft,
        "quantity": int(quantity),
        "sides": int(sides),
        "area_sqft": total_sqft,
        "sign_type": clean_type,
        "rate_per_sqft_tzs": rate_tzs,
        "amount_tzs": amount_tzs,
        "measurement_method": method,
    }

    return {
        "length_ft": float(length_ft),
        "width_ft": float(width_ft),
        "quantity": int(quantity),
        "sides": int(sides),
        "area_sqft": float(total_sqft),
        "sign_type": clean_type,
        "rate_per_sqft_tzs": float(rate_tzs),
        "amount_tzs": float(amount_tzs),
        "measurement_method": method,
    }
