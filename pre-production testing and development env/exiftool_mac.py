import os
import json
import subprocess
import re

exiftool_path = "/usr/local/bin/exiftool"  # change if needed

def extract_exif_to_json(raw_img):
    """
    Pull EXIF data from an image and save as JSON file.
    Returns the filename or None if it fails.
    """
    # check if file exists first
    if not os.path.exists(raw_img):
        print(f"File not found: {raw_img}")
        return None

    out_dir = os.path.dirname(raw_img)

    # new filename with next available version
    def next_output_name(img_path, dir_path):
        name = os.path.splitext(os.path.basename(img_path))[0]
        pat = re.compile(rf"{re.escape(name)}_exiftool_v(\d+)\.txt") 
        nums = []
        for fname in os.listdir(dir_path):
            m = pat.match(fname)
            if m:
                nums.append(int(m.group(1)))
        v = max(nums) + 1 if nums else 1
        return os.path.join(dir_path, f"{name}_exiftool_v{v}.txt")

    out_json = next_output_name(raw_img, out_dir)

    # try:
    #     result = subprocess.run(
    #         [exiftool_path, "-json", raw_img],
    #         capture_output=True, text=True, check=True
    #     )
    #     # for when ExifTool returns a list 
    #     data = json.loads(result.stdout)[0]
    #     with open(out_json, "w", encoding="utf-8") as jf:
    #         json.dump(data, jf, indent=4)
    #     print(f"Saved EXIF to: {out_json}")
    #     return out_json
    # except subprocess.CalledProcessError as err:
    #     print("ExifTool error:", err.stderr)
    #     return None
    # except Exception as ex:
    #     print("Unexpected error:", ex)
    #     return None

