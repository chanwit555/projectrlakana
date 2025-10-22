# from django.http import Http404
from django.http import Http404
from django.contrib.auth.decorators import login_required
from django.urls import reverse
from rooms.models import Notification
# Tenant-only repair request page (locked to their room)
@login_required
def repair_request_tenant(request):
	# Only tenants (non-owners) can access
	if hasattr(request.user, 'is_owner') and request.user.is_owner:
		raise Http404()
	# Get the room the tenant is currently renting
	room = Room.objects.filter(bookings__user=request.user, bookings__is_confirmed=True).first()
	if not room:
		return render(request, 'repairs/repair_request_tenant.html', {'room': None, 'error': 'ไม่พบห้องที่คุณเช่าอยู่'})
	if request.method == 'POST':
		description = request.POST.get('description', '')
		preferred_date = request.POST.get('preferred_date', None)
		priority = request.POST.get('priority', 'low')
		# TODO: handle file uploads if needed
		from .models import RepairRequest
		rr = RepairRequest.objects.create(
			tenant=request.user,
			room=room,
			description=description,
			preferred_date=preferred_date,
			status='pending',
		)
		# create notification for owner
		try:
			owner = room.owner
			Notification.objects.create(
				recipient=owner,
				title=f"แจ้งซ่อมห้อง {room.number}",
				message=f"ผู้เช่า {request.user.get_full_name() or request.user.username} แจ้งซ่อม: {description[:140]}",
				url=reverse('repair_list')
			)
		except Exception:
			pass
		# TODO: handle priority field if model supports it
		return redirect('repair_list')
	today = None
	from django.utils import timezone
	today = timezone.now().date()
	return render(request, 'repairs/repair_request_tenant.html', {'room': room, 'today': today})
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from .models import RepairRequest
from rooms.models import Room
from .forms import RepairRequestForm
from .models import RepairImage
from django.contrib import messages
import logging

logger = logging.getLogger(__name__)
from django.shortcuts import get_object_or_404


@login_required
def repair_list(request):
	# Owners see all repair notifications and all rooms; tenants see only their requests and their rooms
	if request.user.is_owner:
		repairs = RepairRequest.objects.all().order_by('-created_at')
		rooms = Room.objects.all().order_by('number')
	else:
		repairs = RepairRequest.objects.filter(tenant=request.user).order_by('-created_at')
		rooms = Room.objects.filter(bookings__user=request.user, bookings__is_confirmed=True).distinct().order_by('number')
	total_repairs = repairs.count()
	pending_repairs = repairs.filter(status='pending').count()
	in_progress_repairs = repairs.filter(status='in_progress').count()
	completed_repairs = repairs.filter(status='completed').count()

	context = {
		'repairs': repairs,
		'total_repairs': total_repairs,
		'pending_repairs': pending_repairs,
		'in_progress_repairs': in_progress_repairs,
		'completed_repairs': completed_repairs,
		'rooms': rooms,
	}
	return render(request, 'repairs/repair_list.html', context)


@login_required
def create_repair(request):
	# Only tenants (non-owners) can submit repair requests
	if hasattr(request.user, 'is_owner') and request.user.is_owner:
		return redirect('repair_list')


	# Build rooms queryset for this user (used for GET and POST invalid case)
	# Only allow tenants who currently occupy a room to submit repair requests
	rooms = Room.objects.filter(bookings__user=request.user, bookings__is_confirmed=True).distinct()
	if not rooms.exists():
		# user is not currently a tenant -> cannot submit
		messages.error(request, 'คุณยังไม่มีห้องที่เช่า ไม่สามารถแจ้งซ่อมได้')
		return redirect('repair_list')

	if request.method == 'POST':
		# Debug: log incoming POST keys and uploaded file names to help diagnose issues
		logger.debug('create_repair POST keys: %s', list(request.POST.keys()))
		logger.debug('create_repair FILES keys: %s', list(request.FILES.keys()))
		for k, f in request.FILES.items():
			try:
				logger.debug('Uploaded file for %s: name=%s size=%s', k, f.name, f.size)
			except Exception:
				pass
		form = RepairRequestForm(request.POST, request.FILES)
		# restrict room choices to the computed queryset
		form.fields['room'].queryset = rooms
		if form.is_valid():
			rr = form.save(commit=False)
			rr.tenant = request.user
			# Save contact and priority into model fields
			rr.contact_name = form.cleaned_data.get('contact_name', '')
			rr.contact_phone = form.cleaned_data.get('contact_phone', '')
			rr.contact_email = form.cleaned_data.get('contact_email', '')
			rr.priority = form.cleaned_data.get('priority', 'low') or 'low'
			# attempt to save and catch DB/storage errors
			try:
				rr.save()
			except Exception as e:
				logger.exception('Failed to save RepairRequest: %s', e)
				messages.error(request, 'เกิดข้อผิดพลาดขณะบันทึกคำขอซ่อม โปรดติดต่อผู้ดูแลระบบ')
				return render(request, 'repairs/create_repair.html', {'form': form, 'rooms_count': rooms.count()})
			# Save uploaded images (multiple)
			files = request.FILES.getlist('images')
			for f in files[:10]:
				try:
					RepairImage.objects.create(repair_request=rr, image=f)
				except Exception as e:
					logger.exception('Failed to save RepairImage: %s', e)
					messages.warning(request, 'ไม่สามารถบันทึกรูปภาพบางไฟล์ได้')
			# notify owner
			try:
				owner = rr.room.owner
				Notification.objects.create(
					recipient=owner,
					title=f"แจ้งซ่อมห้อง {rr.room.number}",
					message=f"ผู้เช่า {request.user.get_full_name() or request.user.username} ส่งคำร้อง: {rr.description[:140]}",
					url=reverse('repair_list')
				)
			except Exception:
				pass
			messages.success(request, 'ส่งคำขอซ่อมเรียบร้อย')
			return redirect('repair_list')
		# if form invalid, log and show errors to the user so we can debug
		else:
			# collect field errors
			err_list = []
			for field, errs in form.errors.items():
				for e in errs:
					err_list.append(f"{field}: {e}")
			logger.warning('RepairRequestForm invalid: %s', err_list)
			# show a helpful message to the user (short) and the detailed errors
			messages.error(request, 'พบข้อผิดพลาดในการส่งคำขอ กรุณาตรวจสอบฟอร์มด้านล่าง')
			for err in err_list:
				messages.error(request, err)
	else:
		# Prefill contact info from user profile
		initial = {
			'contact_name': request.user.get_full_name() or request.user.username,
			'contact_email': request.user.email,
		}
		# If tenant has exactly one room, preselect it
		if rooms.count() == 1:
			initial['room'] = rooms.first()
		form = RepairRequestForm(initial=initial)
		form.fields['room'].queryset = rooms

	rooms_count = rooms.count()
	return render(request, 'repairs/create_repair.html', {'form': form, 'rooms_count': rooms_count})
