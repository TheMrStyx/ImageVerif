# exif_extraction.py
import os
import json
import subprocess

def extract_exif(input_file, exiftool_path="exiftool"):
    """
    Extracts EXIF metadata from a RAW file using ExifTool and returns it as a dictionary.

    Args:
        input_file (str): Path to the image file.
        exiftool_path (str): Path to the ExifTool executable (default is 'exiftool').

    Returns:
        dict: EXIF metadata parsed from the image.
    """
    if not os.path.exists(input_file):
        raise FileNotFoundError(f"File not found: {input_file}")

    try:
        result = subprocess.run(
            [exiftool_path, "-json", input_file],
            capture_output=True, text=True, check=True
        )
        exif_data = json.loads(result.stdout)[0]  # ExifTool returns a list of dicts
        return exif_data

    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"ExifTool failed: {e.stderr}")
