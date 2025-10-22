from django.shortcuts import render, redirect
from django.contrib.auth import login
from django.contrib import messages
from .forms import SignUpForm
from .models import User
from .utils import send_verification_email

from django.utils.http import urlsafe_base64_decode
from django.contrib.auth.tokens import default_token_generator
from django.utils.encoding import force_str
from django.utils import timezone

OWNER_IDS = ['Asin_2260', '268455']


def signup(request):
	if request.method == 'POST':
		form = SignUpForm(request.POST)
		if form.is_valid():
			user = form.save(commit=False)
			# Ensure email from the form is stored on the user
			email = form.cleaned_data.get('email')
			if email:
				user.email = email
			# ถ้าเลือกเป็นเจ้าของหอ ต้องใช้ id ที่กำหนด
			if form.cleaned_data.get('is_owner'):
				if user.username not in OWNER_IDS:
					form.add_error('username', 'ID เจ้าของหอต้องเป็น Asin_2260 หรือ 268455')
					# fall through to re-render and show errors
				else:
					user.is_owner = True
			if not form.errors:
				user.save()
				# send verification email (non-blocking)
				try:
					send_verification_email(request, user)
				except Exception:
					# don't fail signup if email sending fails during dev
					import logging
					logging.getLogger(__name__).exception('Failed to send verification email')
				login(request, user)
				messages.success(request, 'สมัครสมาชิกสำเร็จ ยินดีต้อนรับ (กรุณายืนยันอีเมล หากต้องการ)')
				return redirect('home')
		# If we get here, form is invalid
		# Add errors to messages so they are visible in templates that might not show form errors
		for field, errs in form.errors.items():
			for e in errs:
				messages.error(request, f"{field}: {e}")
		return render(request, 'accounts/signup.html', {'form': form})
	else:
		form = SignUpForm()
	return render(request, 'accounts/signup.html', {'form': form})


def verify_email(request, uidb64, token):
	try:
		uid = force_str(urlsafe_base64_decode(uidb64))
		user = User.objects.get(pk=uid)
	except Exception:
		user = None
	if user is not None and default_token_generator.check_token(user, token):
		user.is_email_verified = True
		user.email_verified_at = timezone.now()
		user.save()
		messages.success(request, 'ยืนยันอีเมลเรียบร้อยแล้ว')
		return redirect('home')
	messages.error(request, 'ลิงก์ยืนยันไม่ถูกต้องหรือหมดเวลา')
	return redirect('home')
