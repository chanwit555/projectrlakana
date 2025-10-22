from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User

class SignUpForm(UserCreationForm):
    email = forms.EmailField(label='อีเมล', required=True)
    is_owner = forms.BooleanField(label='สมัครเป็นเจ้าของหอพัก', required=False)
    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2', 'is_owner')
        labels = {
            'username': 'ชื่อผู้ใช้',
            'password1': 'รหัสผ่าน',
            'password2': 'ยืนยันรหัสผ่าน',
            'is_owner': 'สมัครเป็นเจ้าของหอพัก',
        }
