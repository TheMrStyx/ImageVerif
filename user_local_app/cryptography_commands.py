# cryptography_commands.py
# all hashing and encryption stuff for project goes here

import os
import base64
import secrets
import json
import hashlib
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding as asym_padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

# quick random key for hashing, 32 bytes
def generate_hash_key():
    return base64.urlsafe_b64encode(secrets.token_bytes(32)).decode()

def generate_aes_key():
    return os.urandom(32)

def aes_encrypt(data, key):
    iv = os.urandom(16)
    cipher = Cipher(algorithms.AES(key), modes.CFB(iv))
    encryptor = cipher.encryptor()
    ciphertext = encryptor.update(data) + encryptor.finalize()
    return iv + ciphertext

def aes_decrypt(data, key):
    iv = data[:16]
    cipher = Cipher(algorithms.AES(key), modes.CFB(iv))
    decryptor = cipher.decryptor()
    return decryptor.update(data[16:]) + decryptor.finalize()

def hash_image(image_path, hash_key):
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"❌ Image not found: {image_path}")
    hasher = hashlib.sha256()
    hasher.update(hash_key.encode())
    with open(image_path, "rb") as f:
        while chunk := f.read(4096):
            hasher.update(chunk)
    return hasher.hexdigest()

def generate_rsa_keypair():
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048
    )
    public_key = private_key.public_key()
    return private_key, public_key

def sign_hash(private_key, image_hash):
    signature = private_key.sign(
        image_hash.encode(),
        asym_padding.PSS(
            mgf=asym_padding.MGF1(hashes.SHA256()),
            salt_length=asym_padding.PSS.MAX_LENGTH
        ),
        hashes.SHA256()
    )
    return base64.b64encode(signature).decode()

def verify_signature(public_key, image_hash, signature):
    sig_bytes = base64.b64decode(signature)
    try:
        public_key.verify(
            sig_bytes,
            image_hash.encode(),
            asym_padding.PSS(
                mgf=asym_padding.MGF1(hashes.SHA256()),
                salt_length=asym_padding.PSS.MAX_LENGTH
            ),
            hashes.SHA256()
        )
        return True
    except:
        return False

def encrypt_signed_hash(public_key, signed_hash):
    signed_hash_bytes = base64.b64decode(signed_hash)
    encrypted_data = public_key.encrypt(
        signed_hash_bytes,
        asym_padding.OAEP(
            mgf=asym_padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None
        )
    )
    return base64.b64encode(encrypted_data).decode()

def decrypt_signed_hash(private_key, encrypted_data):
    encrypted_data_bytes = base64.b64decode(encrypted_data)
    decrypted_data = private_key.decrypt(
        encrypted_data_bytes,
        asym_padding.OAEP(
            mgf=asym_padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None
        )
    )
    return decrypted_data.decode()

def encrypt_signed_hash_aes(aes_key, signed_hash):
    signed_hash_bytes = base64.b64decode(signed_hash)
    iv = os.urandom(16)
    cipher = Cipher(algorithms.AES(aes_key), modes.CBC(iv))
    encryptor = cipher.encryptor()
    pad_len = 16 - (len(signed_hash_bytes) % 16)
    signed_hash_bytes += bytes([pad_len] * pad_len)
    encrypted_data = encryptor.update(signed_hash_bytes) + encryptor.finalize()
    return base64.b64encode(iv + encrypted_data).decode()

def decrypt_signed_hash_aes(aes_key, encrypted_data):
    encrypted_data_bytes = base64.b64decode(encrypted_data)
    iv = encrypted_data_bytes[:16]
    encrypted_hash = encrypted_data_bytes[16:]
    cipher = Cipher(algorithms.AES(aes_key), modes.CBC(iv))
    decryptor = cipher.decryptor()
    decrypted_data = decryptor.update(encrypted_hash) + decryptor.finalize()
    pad_len = decrypted_data[-1]
    decrypted_data = decrypted_data[:-pad_len]
    return base64.b64encode(decrypted_data).decode()

def private_key_to_pem(private_key):
    return private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption()
    ).decode("utf-8")

def public_key_to_pem(public_key):
    return public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    ).decode("utf-8")

def strip_pem_headers(pem_str):
    # Remove header/footer and newlines from PEM (just base64 bit left).
    lines = pem_str.strip().splitlines()
    return ''.join(line for line in lines if not line.startswith('-----'))

# below is a quick utility for the user/pubkey/website registration
def sign_and_encrypt_pubkey(user_public_key, system_private_key, system_public_key, system_aes_key):
    user_pub_bytes = user_public_key.public_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    )
    signature = system_private_key.sign(
        user_pub_bytes,
        asym_padding.PKCS1v15(),
        hashes.SHA256()
    )
    payload = {
        'user_pubkey_der_b64': base64.b64encode(user_pub_bytes).decode(),
        'signature_b64': base64.b64encode(signature).decode(),
        'signer_pubkey_pem': public_key_to_pem(system_public_key)
    }
    payload_bytes = json.dumps(payload).encode('utf-8')
    ciphertext = aes_encrypt(payload_bytes, system_aes_key)
    os.makedirs('dump', exist_ok=True)
    outpath = os.path.join('dump', 'signed_encrypted_user_pubkey.bin')
    with open(outpath, 'wb') as f:
        f.write(ciphertext)
    print(f"✅ Saved encrypted signature bundle to: {outpath}")

    # quick check to make sure it decrypts and validates
    with open(outpath, 'rb') as f:
        ct_read = f.read()
    decrypted = aes_decrypt(ct_read, system_aes_key)
    decoded = json.loads(decrypted.decode('utf-8'))
    recovered_pubkey_bytes = base64.b64decode(decoded['user_pubkey_der_b64'])
    recovered_signature = base64.b64decode(decoded['signature_b64'])
    signer_pubkey = serialization.load_pem_public_key(decoded['signer_pubkey_pem'].encode())
    try:
        signer_pubkey.verify(
            recovered_signature,
            recovered_pubkey_bytes,
            asym_padding.PKCS1v15(),
            hashes.SHA256()
        )
        print("✅ Signature is VALID and matches the included user public key!")
    except Exception as e:
        print("❌ Signature INVALID! Details:", e)

# Quick image signature verification, matches style of above
def verify_image_signature(jpeg_path, sig_path, pubkey_pem_path):
    try:
        with open(pubkey_pem_path, 'rb') as f:
            website_pubkey = serialization.load_pem_public_key(f.read())
        with open(jpeg_path, 'rb') as f:
            jpeg_bytes = f.read()
        with open(sig_path, 'rb') as f:
            sig_bytes = f.read()
        digest = hashes.Hash(hashes.SHA256())
        digest.update(jpeg_bytes)
        image_hash = digest.finalize()
        website_pubkey.verify(
            sig_bytes,
            image_hash,
            asym_padding.PKCS1v15(),
            hashes.SHA256()
        )
        return True, "Signature is VALID. Image is authentic and untampered."
    except Exception as e:
        return False, f"Signature is INVALID or verification failed: {e}"

