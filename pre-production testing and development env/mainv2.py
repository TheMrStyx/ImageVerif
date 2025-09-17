import warnings
import os
import random
import string
import json

from crop_detection import (
    detect_crop,
    detect_crop_without_exif,
    compare_pixel_counts,
    get_raw_pixel_count
)
from exif_serials import update_exif_tag
from exiftool_mac import extract_exif_to_json
from database.db_commands import get_image, get_camera, get_author, clear_database, insert_image
from cryptography_commands import (
    generate_hash_key, hash_image, generate_rsa_keypair,
    sign_hash, encrypt_signed_hash, decrypt_signed_hash, verify_signature, generate_aes_key,
    encrypt_signed_hash_aes, decrypt_signed_hash_aes
)
from encryption_commands import *
from cryptography.hazmat.primitives import hashes

raw_image_path = "./img_samples/unedited_raw.RW2"
exif_file_path = "./img_samples/unedited_raw_exiftool_v1.txt"

class CameraChecker:
    def __init__(self, exifFile, profilePath="camera_profiles.json"):
        # read the exif metadata from file
        with open(exifFile, "r", encoding="utf-8") as metaF:
            self.exif_data = json.load(metaF)

        make = self.exif_data.get("Make", "UnknownMake").replace(' ', '_')
        model = self.exif_data.get("Model", "UnknownModel").replace(' ', '_')
        profName = f"{make}-{model}"

        # try loading camera profiles (might not exist yet)
        try:
            with open(profilePath, "r", encoding="utf-8") as profF:
                self.profiles = json.load(profF)
        except Exception as e:
            print("Could not load camera profiles:", e)
            self.profiles = {}

        if profName in self.profiles:
            self.defaults = self.profiles[profName]
            print(f"Loaded profile for {profName}")
        else:
            warnings.warn(f"No profile for {profName}.")
            self.defaults = {}

        # Assign all exif attributes to the object, making them easier to use
        for k, v in self.exif_data.items():
            attr = k.replace(' ', '_').replace('-', '_')
            setattr(self, attr, v)

        self._check_defaults()

    def _check_defaults(self):
        if not self.defaults:
            warnings.warn("No defaults to compare.")
            return

        issues = []

        exact = self.defaults.get("exact", {})
        for k, exp in exact.items():
            actual = self.exif_data.get(k)
            if str(actual).strip() != str(exp).strip():
                issues.append((k, exp, actual))

        required = self.defaults.get("required", [])
        for r in required:
            if r not in self.exif_data:
                issues.append((r, "required", "missing"))

        allowed = set(exact.keys()).union(required)
        extra = set(self.exif_data.keys()) - allowed
        if extra:
            extraWarn = "Extra EXIF parameters detected:\n"
            for x in extra:
                extraWarn += f"  - {x}\n"
            warnings.warn(extraWarn)

        if issues:
            msg = "EXIF data mismatches:\n"
            for k, exp, act in issues:
                msg += f"  - {k}: Expected {exp}, got {act}\n"
            warnings.warn(msg)
        elif not extra:
            print("EXIF parameters are all fine.")
        else:
            print("There are some unexpected EXIF parameters.")

    def pixel_discrepancy_check(self, rawPath):
        actualPix = get_raw_pixel_count(rawPath)
        try:
            expectedPix = self.SensorWidth * self.SensorHeight
        except Exception as e:
            print("Sensor dimensions missing or wrong in EXIF?", e)
            return

        try:
            diff = abs(actualPix - expectedPix)
            percent = round((diff / expectedPix) * 100, 2)
        except ZeroDivisionError:
            print("Expected pixel count is zero.")
            return

        exp_percent = self.defaults.get("expected_pixel_count_discrepancy_percent", 0)

        if percent == exp_percent:
            print(f"Pixel count discrepancy ({percent}%) matches expected ({exp_percent}%).")
        else:
            warnings.warn(f"Pixel count discrepancy: {percent}% (expected {exp_percent}%)")

if __name__ == "__main__":
    # load exif and profile
    cam = CameraChecker(exif_file_path)
    cam.pixel_discrepancy_check(raw_image_path)

    print("# Cropping check (EXIF):")
    try:
        crop_result = detect_crop(raw_image_path, exif_file_path)
        if crop_result:
            print("Cropping detected using EXIF.")
        else:
            print("No cropping detected (EXIF).")
    except ValueError as e:
        print("Error with EXIF cropping check:", e)

    print("\n # Cropping check (Edge Analysis):")
    crop2 = detect_crop_without_exif(raw_image_path)
    if crop2:
        print("Cropping detected (Edge analysis).")
    else:
        print("No cropping detected (Edge analysis).")

    # pixel count comparison
    print("\n # Pixel count consistency check:")
    pcc = compare_pixel_counts(raw_image_path, exif_file_path)
    print(f"Actual pixels: {pcc['actual_pixels']}")
    print(f"Expected pixels (EXIF): {pcc['expected_pixels']}")
    print(f"Difference: {pcc['difference']} ({pcc['percentage_difference']:.2f}%)")

    if pcc["match"]:
        print("Pixel count matches.")
    elif pcc['percentage_difference'] < 1.0:
        print("Minor pixel count difference detected.")
    else:
        print("Significant pixel count discrepancy detected. Possible cropping?")

    print("\n$ Checking pixel discrepancy with profile:")
    cam.pixel_discrepancy_check(raw_image_path)

    image_path = raw_image_path  # Used below

def generateID():
    # generate random 8-char string for IDs
    pool = string.ascii_uppercase + string.digits
    return ''.join(random.choice(pool) for _ in range(8))

def get_unique_id():
    # keep trying until we get an unused id
    tries = 0
    while True:
        candidate = generateID()
        if get_image(candidate) is None:
            return candidate
        else:
            if tries < 3:
                print("Duplicate ID, retrying...")
            tries += 1

rand_id = get_unique_id()
print(f"Generated image serial: {rand_id}")

# Placeholder for hashing, signing, etc
def process_img(imgpath):
    # hashing
    key = generate_hash_key()
    img_hash = hash_image(imgpath, key)
    print(f"Image hash: {img_hash}")

    priv, pub = generate_rsa_keypair()
    sig = sign_hash(priv, img_hash)
    print(f"Signature: {sig}")

    aes = generate_aes_key()
    enc = encrypt_signed_hash_aes(aes, sig)
    print(f"Encrypted hash: {enc}")

    dec = decrypt_signed_hash_aes(aes, enc)
    print(f"Decrypted signature: {dec}")

    ok = verify_signature(pub, img_hash, sig)
    print(f"Signature valid? {ok}")

# Uncomment if you want to test this with actual files
# process_img(image_path)
