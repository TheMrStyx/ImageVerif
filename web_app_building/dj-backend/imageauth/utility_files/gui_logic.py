# gui/utility_files/gui_logic.py

import os
import random
import string
from typing import Tuple, List
from .cryptography_commands import process_image
from imageauth.models import Camera
from .cropping_detection import (
    detect_crop,
    detect_crop_without_exif,
    compare_pixel_counts,
    get_raw_pixel_count
)
from .exif_extraction import extract_exif

def test_message() -> str:
    return "✅ This message was returned from gui_logic.py"

def get_exif_as_list(image_path: str) -> List[str]:
    """
    Extracts EXIF data and returns it as a list of key-value strings.
    """
    try:
        exif_data = extract_exif(image_path)
        return [f"{key}: {value}" for key, value in exif_data.items()]
    except Exception as e:
        return [f"Error extracting EXIF: {e}"]

# def check_exif_integrity(exif_data: dict) -> Tuple[bool, List[str], dict]:
#     cam_name = f"{exif_data.get('Make', '').strip()} {exif_data.get('Model', '').strip()}".strip()
#     try:
#         cam = Camera.objects.get(CamName=cam_name)
#         defaults = cam.JSONContents
#     except Camera.DoesNotExist:
#         return False, [f"⚠️ No profile for camera '{cam_name}'"], None

#     try:
#         cam = Camera.objects.get(CamNum=profile_name)
#         defaults = cam.JSONContents  # The camera's JSON profile!
#     except Camera.DoesNotExist:
#         return False, [f"⚠️ No profile for camera '{profile_name}'"], None

#     msgs = []
#     intact = True

#     # 1) exact matches
#     for key, expected in defaults.get("exact", {}).items():
#         actual = exif_data.get(key)
#         if str(actual) != str(expected):
#             intact = False
#             msgs.append(f"'{key}': expected '{expected}', got '{actual}'")

#     # 2) required presence
#     for key in defaults.get("required", []):
#         if key not in exif_data:
#             intact = False
#             msgs.append(f"Missing required key '{key}'")

#     if intact:
#         msgs = ["✅ All EXIF parameters intact"]
#     return intact, msgs, defaults

def check_exif_integrity(exif_data: dict) -> Tuple[bool, List[str], dict]:
    cam_name = f"{exif_data.get('Make', '').strip()} {exif_data.get('Model', '').strip()}".strip()
    try:
        cam = Camera.objects.get(CamName=cam_name)
        defaults = cam.JSONContents
    except Camera.DoesNotExist:
        return False, [f"⚠️ No profile for camera '{cam_name}'"], None

    msgs = []
    intact = True

    for key, expected in defaults.get("exact", {}).items():
        actual = exif_data.get(key)
        if str(actual) != str(expected):
            intact = False
            msgs.append(f"'{key}': expected '{expected}', got '{actual}'")

    for key in defaults.get("required", []):
        if key not in exif_data:
            intact = False
            msgs.append(f"Missing required key '{key}'")

    if intact:
        msgs = ["✅ All EXIF parameters intact"]
    return intact, msgs, defaults



def generate_unique_id() -> str:
    """
    Generates a random 8-character alphanumeric ID.
    """
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))

def run_full_analysis(image_path: str) -> dict:
    """
    Runs the full pipeline.
    """
    results = {
        "exif_intact": False,
        "exif_messages": [],
        "cropped_exif": None,
        "cropped_edge": None,
        "pixel_difference_pct": None,
        "pixel_discrepancy_msg": None,
        "unique_id": None,
    }

    try:
        # 1) EXIF
        exif_data = extract_exif(image_path)
        intact, exif_msgs, defaults = check_exif_integrity(exif_data)
        results["exif_intact"] = intact
        results["exif_messages"] = exif_msgs

        # 2) Cropping detection
        cropped_exif = detect_crop(image_path)
        results["cropped_exif"] = bool(cropped_exif)
        results["exif_messages"].append(
            "⚠️ Cropping detected (EXIF)." if cropped_exif
            else "✅ No cropping detected (EXIF)."
        )

        cropped_edge = detect_crop_without_exif(image_path)
        results["cropped_edge"] = bool(cropped_edge)
        results["exif_messages"].append(
            "⚠️ Cropping detected (Edge)." if cropped_edge
            else "✅ No cropping detected (Edge)."
        )

        # 3) Pixel-count consistency
        pc = compare_pixel_counts(image_path)
        pct = pc.get("percentage_difference")
        results["pixel_difference_pct"] = pct
        results["exif_messages"].append(f"🔹 Pixel difference: {pct:.2f}%")

        # 4) Pixel-count vs expected discrepancy in profile (if present)
        sw = exif_data.get("SensorWidth")
        sh = exif_data.get("SensorHeight")
        msg = ""
        expected_discrepancy = 0
        if sw and sh:
            actual = get_raw_pixel_count(image_path)
            expected = sw * sh
            pct2 = round(abs(actual - expected) / expected * 100, 2)
            if defaults and "expected_pixel_count_discrepancy_percent" in defaults:
                expected_discrepancy = defaults["expected_pixel_count_discrepancy_percent"]
            # Use a small margin for "match" due to rounding
            if abs(pct2 - expected_discrepancy) < 0.01:
                msg = f"✅ Raw vs EXIF pixel discrepancy {pct2:.2f}% matches expected"
            elif pct2 < 1.0:
                msg = f"⚠️ Minor raw vs EXIF pixel discrepancy: {pct2:.2f}% (expected: {expected_discrepancy:.2f}%)"
            else:
                msg = f"❌ Significant raw vs EXIF pixel discrepancy: {pct2:.2f}% (expected: {expected_discrepancy:.2f}%)"
        else:
            msg = "⚠️ SensorWidth/Height missing in EXIF, skipped raw vs EXIF pixel check"
        results["pixel_discrepancy_msg"] = msg
        results["exif_messages"].append(msg)

        # 5) Unique ID
        uid = generate_unique_id()
        results["unique_id"] = uid
        results["exif_messages"].append(f"✅ Generated Unique ID: {uid}")

        process_image(image_path)  # This will run your crypto pipeline and print outputs

    except Exception as e:
        results["exif_messages"] = [f"❌ Analysis error: {e}"]

    return results
