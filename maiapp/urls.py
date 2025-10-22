# maiapp/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('payment/qr/<str:amount>/', views.payment_qr, name='payment_qr'),
    path('promptpay/', views.promptpay_form, name='promptpay_form'),
]

def generate_promptpay_payload(mobile, amount=None, merchant_name=None):
    id_clean = ''.join(filter(str.isdigit, mobile))
    aid = "A000000677010111"
    if len(id_clean) == 13:
        merchant_info = f"0016{aid}0213{id_clean}"
    elif len(id_clean) == 10:
        phone_pp = "66" + id_clean[1:]
        merchant_info = f"0016{aid}0113{phone_pp}"
    else:
        raise ValueError("ต้องระบุเลขบัตรประชาชน 13 หลัก หรือเบอร์โทร 10 หลัก")

    payload = "000201"
    payload += "010211"
    payload += f"29{len(merchant_info):02d}{merchant_info}"
    payload += "5303764"
    if amount is not None:
        amount_str = f"{float(amount):.2f}"
        payload += f"54{len(amount_str):02d}{amount_str}"
    payload += "5802TH"
    payload += "6304"
    crc = calculate_crc(payload)
    payload += crc
    return payload