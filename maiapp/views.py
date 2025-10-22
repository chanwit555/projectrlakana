from django.views.decorators.csrf import csrf_exempt
# ฟอร์มสร้าง QR PromptPay แบบ promptpay.io
from .utils import generate_promptpay_payload
@csrf_exempt
def promptpay_form(request):
    qr_code = error = payload = None
    ppid = ''
    if request.method == 'POST':
        ppid = request.POST.get('ppid', '').strip()
        try:
            if not ppid:
                raise ValueError('กรุณากรอกเบอร์โทรหรือเลขบัตรประชาชน')
            qr_code = generate_promptpay_qr(ppid, 1, None)
            payload = generate_promptpay_payload(ppid, 1, None)
            print(f"[PromptPay Payload] {payload}")
        except Exception as e:
            error = str(e)
    return render(request, 'promptpay_form.html', {
        'qr_code': qr_code,
        'payload': payload,
        'error': error,
        'ppid': ppid,
    })
# maiapp/views.py
from django.shortcuts import render, HttpResponse
from django.conf import settings
from .utils import generate_promptpay_qr

def home(request):
    return HttpResponse("""
        <h1 style="text-align:center; font-family:sans-serif; margin-top:50px;">
            หอพักลักขณา
        </h1>
        <div style="text-align:center; margin-top:30px;">
            <a href="/payment/qr/3500/" style="font-size:1.3em; padding:12px 24px; background:#27ae60; color:white; text-decoration:none; border-radius:10px; display:inline-block;">
                ชำระค่าห้อง 3,500 บาท
            </a>
        </div>
    """)

def payment_qr(request, amount):
    try:
        amount_val = float(amount)
        if amount_val <= 0:
            amount_val = 3500.0
    except:
        amount_val = 3500.0

    qr_code = generate_promptpay_qr(
        mobile="0623646040",
        amount=amount_val,
        merchant_name="หอพักลักขณา"
    )
    return render(request, 'payment_qr.html', {
        'amount': amount_val,
        'qr_code': qr_code,
        'beneficiary': "หอพักลักขณา"
    })