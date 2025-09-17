import os
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

# ----------------------
# Helper Functions (STUBS/DEMO)
# ----------------------

def generate_hash_key():
    return os.urandom(16)

def hash_image(image_path, key):
    digest = hashes.Hash(hashes.SHA256())
    with open(image_path, 'rb') as f:
        digest.update(f.read())
    return digest.finalize().hex()

def generate_rsa_encryption_keypair():
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_key = private_key.public_key()
    return private_key, public_key

def aes_encrypt(data, key):
    iv = os.urandom(16)
    cipher = Cipher(algorithms.AES(key), modes.CFB(iv))
    encryptor = cipher.encryptor()
    return iv + encryptor.update(data) + encryptor.finalize()

def aes_decrypt(encrypted_data, key):
    iv = encrypted_data[:16]
    cipher = Cipher(algorithms.AES(key), modes.CFB(iv))
    decryptor = cipher.decryptor()
    return decryptor.update(encrypted_data[16:]) + decryptor.finalize()

def rsa_encrypt(data, public_key):
    return public_key.encrypt(
        data,
        padding.PKCS1v15()
    )

def rsa_decrypt(encrypted_data, private_key):
    return private_key.decrypt(
        encrypted_data,
        padding.PKCS1v15()
    )

# ----------------------
# The Process Function
# ----------------------

def process_image(image_path):
    # Ensure the 'dump' folder exists
    dump_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dump')
    os.makedirs(dump_dir, exist_ok=True)

    image_hash_key = generate_hash_key()
    image_hash = hash_image(image_path, image_hash_key)
    print(f"✅ Image Hash: {image_hash}")

    # Digital signature keypair
    signature_private_key, signature_public_key = generate_rsa_encryption_keypair()
    signature = signature_private_key.sign(
        image_hash.encode(),
        padding.PKCS1v15(),
        hashes.SHA256()
    )
    print(f"Digital Signature: {signature.hex()}")

    # Encryption keypair for AES key encryption
    encryption_private_key, encryption_public_key = generate_rsa_encryption_keypair()
    aes_key = os.urandom(32)  # 256 bit AES

    with open(image_path, 'rb') as f:
        image_data = f.read()

    encrypted_image = aes_encrypt(image_data, aes_key)
    encrypted_signature = aes_encrypt(signature, aes_key)
    print(f"Encrypted Image (AES): {encrypted_image.hex()[:64]}...")
    print(f"Encrypted Signature (AES): {encrypted_signature.hex()[:64]}...")

    encrypted_aes_key = rsa_encrypt(aes_key, encryption_public_key)
    print(f"Encrypted AES Key (RSA): {encrypted_aes_key.hex()[:64]}...")

    # Decrypt for demo
    decrypted_aes_key = rsa_decrypt(encrypted_aes_key, encryption_private_key)
    decrypted_image = aes_decrypt(encrypted_image, decrypted_aes_key)
    decrypted_signature = aes_decrypt(encrypted_signature, decrypted_aes_key)

    print(f"Decrypted Image: {decrypted_image[:20]}...")
    print(f"Decrypted Signature (raw bytes): {decrypted_signature[:50]}...")

    # ---- Save signature and image in dump/ ----
    file_extension = os.path.splitext(image_path)[1]
    output_image_path = os.path.join(dump_dir, f"testimage{file_extension}")
    signature_path = os.path.join(dump_dir, "signature.txt")

    with open(signature_path, "wb") as signature_file:
        signature_file.write(decrypted_signature)
    print(f"Decrypted signature saved as: {signature_path}")

    with open(output_image_path, "wb") as image_file:
        image_file.write(decrypted_image)
    print(f"Decrypted image saved as: {output_image_path}")


def strip_pem_headers(pem_str):

    lines = pem_str.strip().splitlines()
    return ''.join(line for line in lines if not line.startswith('-----'))

# ----------------------
# Usage Example
# ----------------------
# process_image("your_image_file.RW2")
