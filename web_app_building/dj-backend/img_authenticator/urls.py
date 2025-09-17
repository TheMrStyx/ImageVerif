from django.contrib import admin
from django.urls import path
from imageauth import views  # import your app's views
from imageauth.views import (
    analyse_image,
    download_encrypted_image_and_signature,
)
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/cameras/', views.camera_list, name='camera_list'),
    path('api/analyse-image/', analyse_image, name='analyse_image'),
    path('api/upload-userkey/', views.upload_userkey, name='upload_userkey'),
    path('api/user-public-keys/', views.user_public_keys, name='user_public_keys'),
    path('api/verify-userkey/', views.verify_userkey, name='verify_userkey'),
    path('api/submit-image/', views.submit_image, name='submit_image'),
    path('api/get-images/', views.get_images, name='get_images'),
    path('api/get-image-by-tag/', views.get_image_by_tag, name='get_image_by_tag'),
    path('api/download-encrypted-zip/', views.download_encrypted_image_and_signature_zip, name='download_encrypted_zip'),
    path('api/download-encrypted-image-and-signature/', views.download_encrypted_image_and_signature, name='download_encrypted_image_and_signature'),
    


    # New endpoint for encrypted image + signature download
    path('api/download-encrypted-image/', download_encrypted_image_and_signature, name='download_encrypted_image'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
