import os
import subprocess

exiftool_path = "/usr/local/bin/exiftool"

def update_exif_tag(img_path, tag, val): #change a single exif tag in an image
    # Quick file check
    if not os.path.exists(img_path):
        print(f"File not found: {img_path}")
        return

    # Try to run exiftool to write the tag
    try:
        result = subprocess.run(
            [
                exiftool_path,
                "-overwrite_original",
                f"-XMP:{tag}={val}",
                img_path],
            capture_output=True, text=True, check=True
        )
        print(f"Set tag {tag} to '{val}' in {img_path}")
    except subprocess.CalledProcessError as e:
        print("ExifTool error:", e.stderr)
    except Exception as ex:
        print("Something else went wrong:", ex)


