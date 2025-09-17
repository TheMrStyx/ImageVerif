from django.db import models

# ---- User Registry Model ----
class UserRegistry(models.Model):
    URN = models.AutoField(primary_key=True)  
    PubKey = models.CharField(max_length=512, unique=True)  
    UIID = models.CharField(max_length=100)  # REMOVE THIS LINE
    CamIDNum = models.CharField(max_length=100)  

    def __str__(self):
        return f"User {self.URN}"

# ---- Images Model ----
class Images(models.Model):
    ImgID = models.AutoField(primary_key=True)
    DateSubmitted = models.DateField(auto_now_add=True)
    TimeSubmitted = models.TimeField(auto_now_add=True)
    OwnerURN = models.IntegerField()
    UIID = models.CharField(max_length=100, unique=True)
    ImageHash = models.CharField(max_length=256)
    Tag = models.CharField(max_length=100, blank=True, null=True) 
    UploadedAt = models.DateTimeField(auto_now_add=True, null=True)
    ImageFile = models.ImageField(upload_to="user_images/", null=True, blank=True)

    def __str__(self):
        return f"{self.OwnerURN} - {self.Tag}"

# ---- Camera Model ----
class Camera(models.Model):
    CamNum = models.CharField(primary_key=True, max_length=8)  # "CAM_001,CAM_002"
    CamName = models.CharField(max_length=100)
    JSONContents = models.JSONField()  

    def __str__(self):
        return self.CamNum
