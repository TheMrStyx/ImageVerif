from django.http import JsonResponse, HttpResponse
from .models import Camera, UserRegistry, Images
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
import base64, json, uuid, os, tempfile, io, zipfile
from .utility_files.cryptography_commands import aes_decrypt, strip_pem_headers
from hashlib import sha256
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import padding
import rawpy
from PIL import Image

# For full image forensics pipeline (imported from utility code)
from .utility_files.gui_logic import run_full_analysis

# AES KEY, not secure, just a demo value
AES_KEY = b'0123456789abcdef0123456789abcdef'

# load server keys (insecure to load this way for production, fine for now)
def load_website_private_key():
    with open('imageauth/utility_files/website_private.pem', 'rb') as f:
        return serialization.load_pem_private_key(f.read(), password=None)

def load_website_public_key():
    with open('imageauth/utility_files/website_public.pem', 'rb') as f:
        return serialization.load_pem_public_key(f.read())

WEBSITE_PRIVATE_KEY_PEM = load_website_private_key()
WEBSITE_PUBLIC_KEY_PEM =  load_website_public_key()

# reads public key from uploaded .bin file (AES encrypted JSON, contains user_pubkey_der_b64)
def extract_pubkey_from_bin(bin_file):
    bin_file.seek(0)
    encrypted_data = bin_file.read()
    decrypted = aes_decrypt(encrypted_data, AES_KEY)
    data = json.loads(decrypted.decode('utf-8'))
    user_pub_bytes = base64.b64decode(data['user_pubkey_der_b64'])
    user_pubkey = serialization.load_der_public_key(user_pub_bytes)
    user_pubkey_pem = user_pubkey.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    ).decode()
    return user_pubkey_pem

# Hashes image file in a memory-safe way (for big uploads)
def compute_image_hash(file_obj):
    hasher = sha256()
    for chunk in file_obj.chunks():
        hasher.update(chunk)
    return hasher.hexdigest()

# Returns camera DB list
def camera_list(request):
    cameras = Camera.objects.all()
    data = [{
        "CamNum": c.CamNum,
        "CamName": c.CamName,
        "JSONContents": c.JSONContents
    } for c in cameras]
    return JsonResponse(data, safe=False)

@csrf_exempt
@require_POST
def analyse_image(request):
    uploaded_file = request.FILES.get('file')
    if not uploaded_file:
        return JsonResponse({'error': 'No file uploaded'}, status=400)
    with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(uploaded_file.name)[-1]) as temp:
        for chunk in uploaded_file.chunks():
            temp.write(chunk)
        temp_path = temp.name
    # run the full image analysis pipeline (external script)
    results = run_full_analysis(temp_path)
    try:
        os.remove(temp_path)
    except Exception:
        pass

    passes_all = (
        results.get("exif_intact")
        and not results.get("cropped_exif")
        and not results.get("cropped_edge")
        and (results.get("pixel_difference_pct") is not None and results.get("pixel_difference_pct") < 1.0)
    )
    results["final_message"] = "Image passes all checks." if passes_all else "Image does not pass all checks."
    return JsonResponse(results)

@csrf_exempt
def upload_userkey(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'POST only'}, status=405)
    uploaded_file = request.FILES.get('file')
    if not uploaded_file:
        return JsonResponse({'error': 'No file uploaded'}, status=400)
    try:
        encrypted_data = uploaded_file.read()
        decrypted = aes_decrypt(encrypted_data, AES_KEY)
        data = json.loads(decrypted.decode('utf-8'))
        user_pub_bytes = base64.b64decode(data['user_pubkey_der_b64'])
        signature = base64.b64decode(data['signature_b64'])
        signer_pubkey_pem = data['signer_pubkey_pem']
        signer_pubkey = serialization.load_pem_public_key(signer_pubkey_pem.encode())
        try:
            signer_pubkey.verify(
                signature,
                user_pub_bytes,
                padding.PKCS1v15(),
                hashes.SHA256()
            )
        except Exception as e:
            return JsonResponse({'error': f'Signature verification failed: {e}'}, status=400)
        user_pubkey = serialization.load_der_public_key(user_pub_bytes)
        user_pubkey_pem = user_pubkey.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        ).decode()
        ur = UserRegistry.objects.create(PubKey=user_pubkey_pem)
        return JsonResponse({'message': 'User public key registered!', 'URN': ur.URN})
    except Exception as e:
        return JsonResponse({'error': f'Processing error: {e}'}, status=500)

def user_public_keys(request):
    keys = UserRegistry.objects.order_by('-URN').values_list('PubKey', flat=True)
    keys_stripped = [strip_pem_headers(key) for key in keys]
    return JsonResponse({"pubkeys": keys_stripped})

@csrf_exempt
def verify_userkey(request):
    if request.method == "POST":
        pubkey = request.POST.get('pubkey')
        if UserRegistry.objects.filter(PubKey=pubkey).exists():
            return JsonResponse({'valid': True})
        return JsonResponse({'valid': False})

@csrf_exempt
def submit_image(request):
    if request.method == "POST":
        bin_file = request.FILES.get('userbin')
        tag = request.POST.get('tag', '')
        image_file = request.FILES.get('file')
        if not bin_file or not image_file:
            return JsonResponse({'error': 'Missing bin or image file'}, status=400)
        try:
            user_pubkey_pem = extract_pubkey_from_bin(bin_file)
        except Exception as e:
            return JsonResponse({'error': f'Failed to decode bin: {e}'}, status=400)
        try:
            user = UserRegistry.objects.get(PubKey=user_pubkey_pem)
        except UserRegistry.DoesNotExist:
            return JsonResponse({'error': 'User not found'}, status=400)
        passed = True
        if not passed:
            return JsonResponse({'error': 'Image failed authenticity checks'}, status=400)
        # Calculate hash, check for duplicate
        image_hash = sha256()
        for chunk in image_file.chunks():
            image_hash.update(chunk)
        hash_hex = image_hash.hexdigest()
        if Images.objects.filter(ImageHash=hash_hex).exists():
            return JsonResponse({'error': 'Image has already been uploaded'}, status=400)
        uiid = str(uuid.uuid4())
        img_obj = Images.objects.create(
            OwnerURN=user.URN,
            ImageHash=hash_hex,  
            UIID=uiid,       
            Tag=tag,
            ImageFile=image_file
        )
        return JsonResponse({'success': True, 'image_id': img_obj.pk, 'tag': tag})

@csrf_exempt
def get_images(request):
    if request.method == "GET":
        pubkey = request.GET.get('pubkey')
        try:
            user = UserRegistry.objects.get(PubKey=pubkey)
        except UserRegistry.DoesNotExist:
            return JsonResponse({'error': 'User not found'}, status=400)
        images = Images.objects.filter(OwnerURN=user.URN)
        result = []
        for img in images:

            result.append({
                "image_id": img.pk,
                "image_url": "/media/path/to/img",
                "signature": "DIGITAL_SIGNATURE_BASE64",
                "watermark_url": "/media/path/to/watermark.jpg"
            })
        return JsonResponse({"images": result})

@csrf_exempt
def get_image_by_tag(request):
    if request.method != "POST":
        return JsonResponse({'error': 'POST only'}, status=405)
    bin_file = request.FILES.get('binfile')
    tag = request.POST.get('tag')
    if not bin_file or not tag:
        return JsonResponse({'error': 'Missing bin file or tag'}, status=400)
    try:
        encrypted_data = bin_file.read()
        decrypted = aes_decrypt(encrypted_data, AES_KEY)
        data = json.loads(decrypted.decode('utf-8'))
        user_pub_bytes = base64.b64decode(data['user_pubkey_der_b64'])
        user_pubkey = serialization.load_der_public_key(user_pub_bytes)
        user_pubkey_pem = user_pubkey.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        ).decode()
        try:
            user = UserRegistry.objects.get(PubKey=user_pubkey_pem)
        except UserRegistry.DoesNotExist:
            return JsonResponse({'error': 'User not found'}, status=404)
        try:
            img = Images.objects.get(OwnerURN=user.URN, Tag=tag)
        except Images.DoesNotExist:
            return JsonResponse({'error': 'No image with that tag for this user'}, status=404)
        image_url = request.build_absolute_uri(img.ImageFile.url)
        resp = {
            "image_id": img.pk,
            "tag": img.Tag,
            "image_url": image_url,
            "signature": "DIGITAL_SIGNATURE_BASE64",
            "watermark_url": "/media/path/to/watermark.jpg"
        }
        return JsonResponse(resp)
    except Exception as e:
        return JsonResponse({'error': f'Processing error: {e}'}, status=500)

# aes encryption for bytes, used to encrypt files before download
def aes_encrypt(data: bytes, key: bytes):
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
    iv = os.urandom(16)
    cipher = Cipher(algorithms.AES(key), modes.CFB(iv))
    encryptor = cipher.encryptor()
    return iv + encryptor.update(data) + encryptor.finalize()

# Converts any image (RAW/JPEG) to jpeg bytes, handles .rw2 (Panasonic RAW)
def convert_image_to_jpeg(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in (".jpg", ".jpeg"):
        with open(path, "rb") as f:
            return f.read()
    elif ext == ".rw2":
        try:
            with rawpy.imread(path) as raw:
                rgb = raw.postprocess()
            out = io.BytesIO()
            Image.fromarray(rgb).save(out, format="JPEG")
            return out.getvalue()
        except Exception as e:
            raise Exception(f"Failed to process RAW image: {e}")
    else:
        raise Exception("Unsupported image format for conversion")

@csrf_exempt
def download_encrypted_image_and_signature(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST only"}, status=405)
    bin_file = request.FILES.get("binfile")
    tag = request.POST.get("tag")
    if not bin_file or not tag:
        return JsonResponse({"error": "Missing bin file or tag"}, status=400)
    try:
        user_pubkey_pem = extract_pubkey_from_bin(bin_file)
        user = UserRegistry.objects.get(PubKey=user_pubkey_pem)
        img_obj = Images.objects.get(OwnerURN=user.URN, Tag=tag)
    except UserRegistry.DoesNotExist:
        return JsonResponse({"error": "User not found"}, status=404)
    except Images.DoesNotExist:
        return JsonResponse({"error": "No image with that tag for this user"}, status=404)
    except Exception as e:
        return JsonResponse({"error": f"Processing error: {e}"}, status=500)
    try:
        jpeg_bytes = convert_image_to_jpeg(img_obj.ImageFile.path)
        digest = hashes.Hash(hashes.SHA256())
        digest.update(jpeg_bytes)
        image_hash = digest.finalize()
        signature = WEBSITE_PRIVATE_KEY_PEM.sign(
            image_hash,
            padding.PKCS1v15(),
            hashes.SHA256()
        )
        encrypted_jpeg = aes_encrypt(jpeg_bytes, AES_KEY)
        encrypted_signature = aes_encrypt(signature, AES_KEY)
        in_memory = io.BytesIO()
        with zipfile.ZipFile(in_memory, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("encrypted_image.jpg.aes", encrypted_jpeg)
            zf.writestr("encrypted_signature.sig.aes", encrypted_signature)
        in_memory.seek(0)
        response = HttpResponse(in_memory.getvalue(), content_type="application/zip")
        response['Content-Disposition'] = f'attachment; filename="image_and_signature_{img_obj.pk}.zip"'
        return response
    except Exception as e:
        return JsonResponse({"error": f"Failed to process image: {e}"}, status=500)

@csrf_exempt
def download_encrypted_image_and_signature_zip(request):
    image_id = request.GET.get("image_id")
    if not image_id:
        return JsonResponse({"error": "Missing image_id"}, status=400)
    try:
        img_obj = Images.objects.get(pk=image_id)
        path = img_obj.ImageFile.path
        jpeg_bytes = convert_image_to_jpeg(path)
        digest = hashes.Hash(hashes.SHA256())
        digest.update(jpeg_bytes)
        image_hash = digest.finalize()
        signature = WEBSITE_PRIVATE_KEY_PEM.sign(
            image_hash,
            padding.PKCS1v15(),
            hashes.SHA256()
        )
        encrypted_jpeg = aes_encrypt(jpeg_bytes, AES_KEY)
        encrypted_signature = aes_encrypt(signature, AES_KEY)
        in_memory = io.BytesIO()
        with zipfile.ZipFile(in_memory, 'w', zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("encrypted_image.jpg.aes", encrypted_jpeg)
            zf.writestr("encrypted_signature.sig.aes", encrypted_signature)
        in_memory.seek(0)
        response = HttpResponse(in_memory, content_type="application/zip")
        response['Content-Disposition'] = f'attachment; filename="image_and_signature_{image_id}.zip"'
        return response
    except Images.DoesNotExist:
        from django.http import Http404
        raise Http404("Image not found")
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)
