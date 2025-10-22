from django import forms
from .models import Notification
from rooms.models import Room


class OwnerNotificationForm(forms.ModelForm):
    """Form for owners to send notifications to tenants. The view will limit recipient choices to tenants in the owner's rooms."""
    class Meta:
        model = Notification
        fields = ['recipient', 'title', 'message', 'url']
        widgets = {
            'message': forms.Textarea(attrs={'rows':4}),
            'url': forms.TextInput(attrs={'placeholder':'Optional URL to link to'}),
        }
from django import forms
from .models import Room, MoveOutRequest
import datetime


class RoomForm(forms.ModelForm):
    # สำหรับการอัปโหลดรูปหลายรูป: ให้ใช้ plain HTML input ใน template เช่น:
    # <input type="file" name="images" multiple accept="image/*" class="form-control" />
    # แล้วใน view ให้เรียก request.FILES.getlist('images') เพื่อนำไฟล์ไปบันทึกเป็น RoomImage

    class Meta:
        model = Room
        fields = ['number', 'size', 'price', 'deposit', 'facilities', 'details', 'image']
        labels = {
            'number': 'เลขห้อง',
            'size': 'ขนาด (ตร.ม.)',
            'price': 'ราคา',
            'deposit': 'เงินมัดจำ',
            'facilities': 'สิ่งอำนวยความสะดวก',
            'details': 'รายละเอียดเพิ่มเติม',
            'image': 'รูปภาพหลัก',
        }
        widgets = {
            'number': forms.TextInput(attrs={
                'class': 'form-control premium-input',
                'placeholder': 'เช่น 101, A-12',
                'style': 'font-size:1.15rem;'
            }),
            'size': forms.TextInput(attrs={
                'class': 'form-control premium-input',
                'placeholder': 'เช่น 30',
                'style': 'font-size:1.15rem;'
            }),
            'price': forms.NumberInput(attrs={
                'class': 'form-control premium-input',
                'placeholder': 'เช่น 6500',
                'style': 'font-size:1.15rem;'
            }),
            'deposit': forms.NumberInput(attrs={
                'class': 'form-control premium-input',
                'placeholder': 'เช่น 2000',
                'style': 'font-size:1.15rem;'
            }),
            'facilities': forms.Textarea(attrs={
                'class': 'form-control premium-input',
                'placeholder': 'เช่น แอร์, ตู้เย็น, ทีวี',
                'style': 'font-size:1.15rem;',
                'rows': 2
            }),
            'details': forms.Textarea(attrs={
                'class': 'form-control premium-input',
                'placeholder': 'รายละเอียดเพิ่มเติม เช่น วิวดี, ใกล้ลิฟต์',
                'style': 'font-size:1.15rem; min-height:140px;',
                'rows': 4
            }),
            'image': forms.ClearableFileInput(attrs={
                'class': 'form-control premium-input',
                'accept': 'image/*'
            }),
        }


class MoveOutForm(forms.ModelForm):
    class Meta:
        model = MoveOutRequest
        fields = ['requested_date', 'clean_or_pay']
        labels = {
            'requested_date': 'วันที่ต้องการย้ายออก',
            'clean_or_pay': 'ทำความสะอาด (ติ๊กถ้าต้องการทำความสะอาด, ถ้าไม่ติ๊กจะจ่าย 500 บาท)'
        }
        widgets = {
            'requested_date': forms.TextInput(attrs={
                'class': 'form-control premium-input',
                'placeholder': 'เช่น 17/10/2025 หรือ 2025-10-17',
                'type': 'date'
            }),
            'clean_or_pay': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            })
        }

    def clean_requested_date(self):
        data = self.cleaned_data.get('requested_date')

        if isinstance(data, str):
            s = data.strip()

            # รองรับรูปแบบ dd/mm/YYYY (ปีพุทธหรือคริสต์)
            if '/' in s:
                parts = s.split('/')
                if len(parts) == 3:
                    d, m, y = parts
                    try:
                        d_i = int(d)
                        m_i = int(m)
                        y_i = int(y)
                        # ถ้าเป็นปีพุทธให้ลบ 543
                        if y_i > 2500:
                            y_i -= 543
                        return datetime.date(y_i, m_i, d_i)
                    except Exception:
                        raise forms.ValidationError('รูปแบบวันที่ไม่ถูกต้อง (เช่น 17/10/2025)')
            
            # รองรับ ISO YYYY-MM-DD
            if '-' in s:
                try:
                    return datetime.date.fromisoformat(s)
                except Exception:
                    raise forms.ValidationError('รูปแบบวันที่ไม่ถูกต้อง (เช่น 2025-10-17)')

        # ถ้าเป็น date object อยู่แล้ว
        return data
