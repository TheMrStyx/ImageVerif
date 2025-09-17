import rawpy
import numpy as np
import json

def get_raw_dimensions(raw_file_path):
    # Finds the width and height of the RAW image.
    with rawpy.imread(raw_file_path) as raw:
        height, width = raw.raw_image_visible.shape
    return width, height

def get_exif_dimensions(exif_file_path):
    # Reads the EXIF file and extracts the original image dimensions.
    if exif_file_path is None:
        return 0, 0
    with open(exif_file_path, "r", encoding="utf-8") as f:
        exif_data = json.load(f)
    original_width = int(exif_data.get("ExifImageWidth", 0))
    original_height = int(exif_data.get("ExifImageHeight", 0))
    return original_width, original_height

def detect_crop(raw_file_path, exif_file_path=None, tolerance=0.01):
    """
    Compares raw height and width to exif height and width to check cropping.
    Returns False (no crop) if exif_file_path is not provided.
    """
    if exif_file_path is None:
        # Can't detect cropping without EXIF reference
        return False
    raw_width, raw_height = get_raw_dimensions(raw_file_path)
    exif_width, exif_height = get_exif_dimensions(exif_file_path)
    if exif_width == 0 or exif_height == 0:
        raise ValueError("EXIF metadata missing original dimensions.")
    # Compute aspect ratios
    raw_aspect_ratio = raw_width / raw_height
    exif_aspect_ratio = exif_width / exif_height
    # Compare aspect ratios within a tolerance range
    if abs(raw_aspect_ratio - exif_aspect_ratio) > tolerance:
        return True  # Cropping detected
    else:
        return False  # No cropping detected

def detect_crop_without_exif(raw_file_path, border_threshold=0.1, tolerance=0.05):
    """
    Detects cropping by analyzing brightness near image edges vs. center.
    """
    with rawpy.imread(raw_file_path) as raw:
        raw_image = raw.raw_image_visible.astype(np.float32)
        height, width = raw_image.shape
        border_x = int(width * border_threshold)
        border_y = int(height * border_threshold)
        # Define center region
        center_region = raw_image[border_y:-border_y, border_x:-border_x]
        # Extract and average each border separately
        top_border = raw_image[:border_y, :]
        bottom_border = raw_image[-border_y:, :]
        left_border = raw_image[:, :border_x]
        right_border = raw_image[:, -border_x:]
        # Compute average brightness of borders and center
        border_brightness = np.mean([
            np.mean(top_border),
            np.mean(bottom_border),
            np.mean(left_border),
            np.mean(right_border)
        ])
        center_brightness = np.mean(center_region)
        # Check brightness difference
        if abs(center_brightness - border_brightness) < tolerance:
            return True  # Cropping detected
        return False  # No cropping detected

def get_raw_pixel_count(raw_file_path):
    """
    Returns the total number of pixels in the RAW image.
    """
    with rawpy.imread(raw_file_path) as raw:
        height, width = raw.raw_image_visible.shape
    return width * height

def get_exif_pixel_count(exif_file_path):
    """
    Returns the expected number of pixels from EXIF sensor metadata.
    Returns 0 if exif_file_path is not provided.
    """
    if exif_file_path is None:
        return 0
    with open(exif_file_path, "r", encoding="utf-8") as f:
        exif_data = json.load(f)
    width = int(exif_data.get("SensorWidth", 0))
    height = int(exif_data.get("SensorHeight", 0))
    if width == 0 or height == 0:
        raise ValueError("EXIF sensor metadata missing original dimensions.")
    return width * height

def compare_pixel_counts(raw_file_path, exif_file_path=None):
    """
    Compares RAW image pixel count with expected EXIF pixel count.
    If exif_file_path is not provided, returns actual pixel count and zeros for others.
    """
    actual_pixels = get_raw_pixel_count(raw_file_path)
    if exif_file_path is None:
        # No EXIF to compare to; just return actual pixel count, and zero out the rest
        return {
            "actual_pixels": actual_pixels,
            "expected_pixels": 0,
            "difference": 0,
            "percentage_difference": 0.0,
            "match": None
        }
    expected_pixels = get_exif_pixel_count(exif_file_path)
    difference = abs(actual_pixels - expected_pixels)
    percentage_difference = (difference / expected_pixels) * 100 if expected_pixels else 0.0
    result = {
        "actual_pixels": actual_pixels,
        "expected_pixels": expected_pixels,
        "difference": difference,
        "percentage_difference": percentage_difference,
        "match": actual_pixels == expected_pixels
    }
    return result
