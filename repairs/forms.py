from django import forms
from .models import RepairRequest
from rooms.models import Room

class RepairRequestForm(forms.ModelForm):
    preferred_date = forms.DateField(required=False, widget=forms.DateInput(attrs={'type':'date'}))
    # model-backed fields (contact and priority)

    class Meta:
        model = RepairRequest
        fields = ['room', 'description', 'preferred_date', 'contact_name', 'contact_phone', 'contact_email', 'priority']
        widgets = {
            'description': forms.Textarea(attrs={'rows':4, 'placeholder':'รายละเอียดปัญหา'}),
        }
        help_texts = {
            'room': 'เลือกห้องที่ต้องการแจ้งซ่อม'
        }
