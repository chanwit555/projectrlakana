from django import forms
from accounts.models import User

class OwnerEmailForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['email']
        labels = {'email': 'อีเมลเจ้าของหอพัก'}
        widgets = {
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'กรอกอีเมลเจ้าของหอพัก'})
        }
