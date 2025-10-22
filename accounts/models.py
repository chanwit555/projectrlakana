from django.db import models
from django.contrib.auth.models import AbstractUser

class User(AbstractUser):
    is_owner = models.BooleanField(default=False)  # False = ผู้เช่า, True = เจ้าของ
    username = models.CharField(max_length=150, unique=True, verbose_name="ชื่อผู้ใช้")
    # Email verification fields
    is_email_verified = models.BooleanField(default=False, verbose_name='อีเมลยืนยันแล้ว')
    email_verified_at = models.DateTimeField(null=True, blank=True)

class LineProfile(models.Model):
    """
    เก็บ mapping ระหว่าง Django User กับ LINE user id
    สร้างเมื่อผู้ใช้ follow bot หรือเมื่อผูกบัญชีด้วย flow ที่คุณจะเพิ่ม
    """
    user = models.ForeignKey('User', null=True, blank=True, on_delete=models.SET_NULL)
    line_user_id = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.line_user_id}" if not self.user else f"{self.user.username} ({self.line_user_id})"
