
import cv2
import numpy as np
import random
import os


# jpg Q50 Quantization Table  and reference table

Q50 = np.array([
    [16,11,10,16,24,40,51,61],
    [12,12,14,19,26,58,60,55],
    [14,13,16,24,40,57,69,56],
    [14,17,22,29,51,87,80,62],
    [18,22,37,56,68,109,103,77],
    [24,35,55,64,81,104,113,92],
    [49,64,78,87,103,121,120,101],
    [72,92,95,98,112,100,103,99]
])
Q_ref = Q50 + 1  # Modified quantization for embedding

# Zigzag signature region (pre-selected movements)
zigzag_indices = [
    (0,1), (1,0), (2,0), (1,1), (0,2), (0,3), (1,2), (2,1),
    (3,0), (4,0), (3,1), (2,2), (1,3), (0,4), (0,5)
]
B = zigzag_indices[:6]  # Use first 6 for signature

# secret position embedding location in tiles
embedding_positions = [(2,2), (3,3), (4,4)]




def dct_blocks(image):
    #DCT applied to each tile 
    h, w = image.shape
    dct_img = np.zeros_like(image, dtype=np.float32)
    for i in range(0, h, 8):
        for j in range(0, w, 8):
            block = image[i:i+8, j:j+8]
            dct_img[i:i+8, j:j+8] = cv2.dct(np.float32(block))
    return dct_img

def idct_blocks(dct_img):
    #inverted DCT
    h, w = dct_img.shape
    img = np.zeros_like(dct_img)
    for i in range(0, h, 8):
        for j in range(0, w, 8):
            block = dct_img[i:i+8, j:j+8]
            img[i:i+8, j:j+8] = cv2.idct(block)
    return img


# Generate authentication bits (DCT signatures)


def generate_authentication_bits(dct_img, seed=54):
    # Gen signature bits for each tile pair 
    h, w = dct_img.shape
    # List of top-left corners for all 8x8 blocks
    blocks = [(i, j) for i in range(0, h, 8) for j in range(0, w, 8)]
    random.Random(seed).shuffle(blocks)
    auth_bits = {}

    for k in range(0, len(blocks) - 1, 2):
        (i1, j1), (i2, j2) = blocks[k], blocks[k+1]
        signature = []
        for x, y in B:
            v1 = dct_img[i1 + x, j1 + y]
            v2 = dct_img[i2 + x, j2 + y]
            signature.append(1 if v1 > v2 else 0)
        # Each block gets half the signature
        auth_bits[(i1, j1)] = signature[:3]
        auth_bits[(i2, j2)] = signature[3:]
    return auth_bits




def embed_watermark(dct_img, auth_bits):
    # Embed authentication bits 
    watermarked = dct_img.copy()
    for (i, j), bits in auth_bits.items():
        for idx, (x, y) in enumerate(embedding_positions):
            bit = bits[idx]
            coeff = dct_img[i + x, j + y]
            q = Q_ref[x, y]
            quant_val = int(round(coeff / q))
            # Adjust quant_val to match target bit
            if quant_val % 2 != bit:
                quant_val += 1 if bit == 1 else -1
            watermarked[i + x, j + y] = quant_val * q
    return watermarked


def verify_watermark(dct_img, auth_bits):
    #Check if the extracted signature matches what was embedded.
    tampered = []
    for (i, j), bits in auth_bits.items():
        extracted = []
        for idx, (x, y) in enumerate(embedding_positions):
            q = Q_ref[x, y]
            coeff = dct_img[i + x, j + y]
            bit = int(round(coeff / q)) % 2
            extracted.append(bit)
        if extracted != bits:
            tampered.append((i, j))
    return tampered


# Full image processing:

def process_image(image_path, quality, seed=54):
    """Embed watermark, simulate compression, verify authenticity."""
    image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    dct_img = dct_blocks(image)
    auth_bits = generate_authentication_bits(dct_img, seed=seed)
    watermarked_dct = embed_watermark(dct_img, auth_bits)
    watermarked_img = np.clip(idct_blocks(watermarked_dct), 0, 255).astype(np.uint8)

    temp_name = "temp_compressed.jpg"
    cv2.imwrite(temp_name, watermarked_img, [cv2.IMWRITE_JPEG_QUALITY, quality])
    compressed = cv2.imread(temp_name, cv2.IMREAD_GRAYSCALE)
    os.remove(temp_name)

    compressed_dct = dct_blocks(compressed)
    tampered = verify_watermark(compressed_dct, auth_bits)
    if tampered:
        print(f"🚨 Tampering detected in {len(tampered)} blocks.")
    else:
        print("✅ Image is authentic. No tampering detected.")
    return tampered

def embed_and_save_color(image_path, output_path, seed=54, quality=90):
    """Embed watermark into Y channel of a color image and save."""
    color_img = cv2.imread(image_path)
    ycrcb = cv2.cvtColor(color_img, cv2.COLOR_BGR2YCrCb)
    y, cr, cb = cv2.split(ycrcb)

    dct_y = dct_blocks(y)
    auth_bits = generate_authentication_bits(dct_y, seed=seed)
    watermarked_dct = embed_watermark(dct_y, auth_bits)
    watermarked_y = np.clip(idct_blocks(watermarked_dct), 0, 255).astype(np.uint8)

    # Merge back and save as color
    watermarked_ycrcb = cv2.merge([watermarked_y, cr, cb])
    watermarked_bgr = cv2.cvtColor(watermarked_ycrcb, cv2.COLOR_YCrCb2BGR)
    cv2.imwrite(output_path, watermarked_bgr, [cv2.IMWRITE_JPEG_QUALITY, quality])
    print(f"💾 Color watermarked image saved to {output_path}")
    return auth_bits

def verify_image(image_path, auth_bits, seed=54):
    """Check for tampering in a possibly edited watermarked image."""
    color_img = cv2.imread(image_path)
    ycrcb = cv2.cvtColor(color_img, cv2.COLOR_BGR2YCrCb)
    y, _, _ = cv2.split(ycrcb)
    dct_y = dct_blocks(y)
    tampered = verify_watermark(dct_y, auth_bits)
    if tampered:
        print(f"🚨 Tampering detected in {len(tampered)} blocks.")
    else:
        print("✅ Image is authentic. No tampering detected.")
    return tampered


image_path = "./img_samples/boat.jpg"
watermarked_path = "./img_samples/boat_watermarked.jpg"


auth_bits = embed_and_save_color(image_path, watermarked_path, quality=90)

verify_image(watermarked_path, auth_bits)
tampered_blocks = verify_image("./img_samples/boat_watermarked_white.jpg", auth_bits)
tampered_blocks = verify_image("./img_samples/boat_watermarked_ai_fill.jpg", auth_bits)
