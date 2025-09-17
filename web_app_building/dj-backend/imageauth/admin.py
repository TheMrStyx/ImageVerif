from django.contrib import admin


from .models import Camera, UserRegistry, Images

admin.site.register(Camera)
admin.site.register(UserRegistry)
admin.site.register(Images)
# Register your models here.
