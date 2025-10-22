from django.contrib.auth.decorators import login_required  # inserted required decorator
from django.utils import timezone
from django.http import HttpResponseForbidden
from django.urls import reverse
from django.db.models import Q
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
import requests
from django.conf import settings
import datetime

# Simple in-process cache to avoid frequent API calls during development.
# Keyed by (q, units). Value: (fetched_at_datetime_utc, data_dict)
WEATHER_CACHE = {}
WEATHER_CACHE_TTL = 300  # seconds
from .models import Room, MoveOutRequest, Booking
from .models import Notification
from .signals import send_notification_email_instance
from .models import RoomImage
from .forms import RoomForm, MoveOutForm
from accounts.models import User
from .forms import OwnerNotificationForm
from django.http import HttpResponseForbidden
from django.urls import reverse


@login_required
def waiting_for_payment(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    # If already paid and approved, redirect to room_list
    if booking.is_paid and booking.owner_approved:
        return redirect('room_list')
    return render(request, 'rooms/waiting_for_payment.html', {'booking': booking})

@login_required
def room_list(request):
    if request.user.is_owner:
        rooms = Room.objects.all()
        total_rooms = rooms.count()
        occupied_rooms = rooms.filter(is_available=False).count()
        available_rooms = rooms.filter(is_available=True).count()
        
        # Calculate total monthly income from occupied rooms
        total_income = sum(room.price for room in rooms if not room.is_available)
        
        context = {
            'rooms': rooms,
            'total_rooms': total_rooms,
            'occupied_rooms': occupied_rooms,
            'available_rooms': available_rooms,
            'total_income': total_income
        }
        return render(request, 'rooms/owner_room_list.html', context)
    else:
        rooms = Room.objects.filter(is_available=True)
        return render(request, 'rooms/room_list.html', {'rooms': rooms})

@login_required
def book_room(request, room_id):
    # หา room ตาม id ก่อน
    room = get_object_or_404(Room, id=room_id)

    # ถ้าไม่ว่าง ให้แจ้งผู้ใช้กลับไปที่หน้ารายการห้องพร้อมข้อความ
    if not room.is_available:
        messages.error(request, 'ขออภัย ห้องนี้ไม่ว่างในขณะนี้')
        return redirect('room_list')

    if request.method == 'POST':
        # ยังไม่ทำให้ห้องไม่ว่าง รอเจ้าของอนุมัติก่อน
        # สร้าง Booking และเปลี่ยนเส้นทางไปยังหน้าชำระเงิน
        return redirect('start_payment_for_room', room_id=room.id)

    facilities_list = [f.strip() for f in room.facilities.split(',')] if room.facilities else []
    return render(request, 'rooms/book_confirm.html', {'room': room, 'facilities_list': facilities_list})


@login_required
def room_detail(request, room_id):
    """Separate room detail page (read-only) with gallery and full info."""
    room = get_object_or_404(Room, id=room_id)
    facilities_list = [f.strip() for f in room.facilities.split(',')] if room.facilities else []
    images = room.room_images.all() if hasattr(room, 'room_images') else []
    return render(request, 'rooms/room_detail.html', {'room': room, 'facilities_list': facilities_list, 'images': images})

@login_required
def add_room(request):
    if not request.user.is_owner:
        messages.error(request, "คุณไม่มีสิทธิ์เข้าถึงหน้านี้")
        return redirect('room_list')

    if request.method == 'POST':
        form = RoomForm(request.POST, request.FILES)
        if form.is_valid():
            room = form.save(commit=False)
            room.owner = request.user
            room.save()
            files = request.FILES.getlist('images')
            if len(files) > 10:
                messages.error(request, "อัพโหลดรูปได้สูงสุด 10 รูปต่อห้อง")
                room.delete()
                return render(request, 'rooms/add_room.html', {'form': form})
            from .models import RoomImage
            for f in files:
                RoomImage.objects.create(room=room, image=f)
            if not room.image and room.room_images.exists():
                room.image = room.room_images.first().image
                room.save()
            messages.success(request, "เพิ่มห้องใหม่เรียบร้อยแล้ว")
            return redirect('room_list')
    else:
        form = RoomForm()

    return render(request, 'rooms/add_room.html', {'form': form})


@login_required
def edit_room(request, room_id):
    room = get_object_or_404(Room, id=room_id)
    if not request.user.is_owner or room.owner != request.user:
        messages.error(request, "คุณไม่มีสิทธิ์แก้ไขห้องนี้")
        return redirect('room_list')
    # Handle image deletion and form submission in one place
    if request.method == 'POST':
        # Deleting an existing image via a hidden input 'delete_image_id'
        delete_image_id = request.POST.get('delete_image_id')
        if delete_image_id:
            try:
                img = RoomImage.objects.get(id=int(delete_image_id), room=room)
                # remove the underlying file from storage if present
                try:
                    if img.image and hasattr(img.image, 'path'):
                        import os
                        if os.path.exists(img.image.path):
                            os.remove(img.image.path)
                except Exception:
                    # non-fatal: if storage backend doesn't expose a path, skip
                    pass
                img.delete()
                messages.success(request, "ลบรูปภาพเรียบร้อยแล้ว")
            except RoomImage.DoesNotExist:
                messages.error(request, "ไม่พบรูปภาพที่ต้องการลบ")
            return redirect('edit_room', room_id=room.id)

        # Regular form processing
        form = RoomForm(request.POST, request.FILES, instance=room)
        if form.is_valid():
            room = form.save(commit=False)
            room.save()

            # handle additional uploaded images
            files = request.FILES.getlist('images')
            existing_count = room.room_images.count()
            if files and existing_count + len(files) > 10:
                messages.error(request, "อัพโหลดรูปได้สูงสุด 10 รูปต่อห้อง")
                return render(request, 'rooms/edit_room.html', {'form': form, 'room': room, 'images': room.room_images.all()})

            from .models import RoomImage
            for f in files:
                RoomImage.objects.create(room=room, image=f)

            # Ensure room.image (thumbnail) is set to first image if missing
            try:
                if not room.image and room.room_images.exists():
                    room.image = room.room_images.first().image
                    room.save()
            except Exception:
                pass

            messages.success(request, "แก้ไขข้อมูลห้องเรียบร้อยแล้ว")
            return redirect('room_list')
    else:
        form = RoomForm(instance=room)

    images = room.room_images.all()
    return render(request, 'rooms/edit_room.html', {'form': form, 'room': room, 'images': images})


@login_required
def delete_room(request, room_id):
    room = get_object_or_404(Room, id=room_id)
    if not request.user.is_owner or room.owner != request.user:
        messages.error(request, "คุณไม่มีสิทธิ์ลบห้องนี้")
        return redirect('room_list')

    if request.method == 'POST':
        room.delete()
        messages.success(request, "ลบห้องเรียบร้อยแล้ว")
        return redirect('room_list')

    return render(request, 'rooms/delete_confirm.html', {'room': room})


@login_required
def request_move_out(request, room_id):
    room = get_object_or_404(Room, id=room_id)
    # Only tenants (not owners) may request move-out
    if getattr(request.user, 'is_owner', False):
        messages.error(request, "เฉพาะผู้เช่าที่สามารถส่งคำขอย้ายออกได้")
        return redirect('room_list')
    if request.method == 'POST':
        form = MoveOutForm(request.POST)
        if form.is_valid():
            m = form.save(commit=False)
            m.tenant = request.user
            m.room = room
            m.save()
            # set room expected move-out date for owner's reference
            try:
                room.expected_move_out = m.requested_date
                room.save()
            except Exception:
                pass

            from .forms import OwnerNotificationForm
            # create notification for the owner
            try:
                from .models import Notification
                owner = room.owner
                url = reverse('owner_moveouts')
                Notification.objects.create(
                    recipient=owner,
                    title=f"คำขอย้ายออกสำหรับห้อง {room.number}",
                    message=f"ผู้เช่า {request.user.get_full_name() or request.user.username} แจ้งย้ายออกวันที่ {m.requested_date}",
                    url=url
                )
            except Exception:
                # non-fatal: if migration/models not ready, skip notification
                pass
            messages.success(request, "ส่งคำขอย้ายออกเรียบร้อยแล้ว")
            return redirect('room_list')
    else:
        form = MoveOutForm()

    # Try to find the latest booking by this user for this room to show status/progress
    try:
        booking = Booking.objects.filter(user=request.user, room=room).order_by('-created_at').first()
    except Exception:
        booking = None

    context = {'form': form, 'room': room, 'booking': booking}
    return render(request, 'rooms/request_move_out.html', context)


@login_required
def start_payment_for_room(request, room_id):
    room = get_object_or_404(Room, id=room_id)
    if not room.is_available:
        messages.error(request, 'ห้องนี้ไม่ว่างแล้ว')
        return redirect('room_list')

    # สร้าง booking ชั่วคราว (ยังไม่ยืนยัน) เพื่อเก็บยอด
    booking = Booking.objects.create(
        user=request.user,
        room=room,
        amount=room.price,
        is_confirmed=False,  # ต้องรอเจ้าของอนุมัติก่อน
        owner_approved=False
    )

    # ยังไม่ทำให้ห้องไม่ว่าง จนกว่าเจ้าของจะอนุมัติ
    # room.is_available = False
    # room.save()

    # เปลี่ยนเส้นทางไปยังหน้า "รอชำระเงิน"
    return redirect('waiting_for_payment', booking_id=booking.id)


@login_required
def confirm_booking(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    if request.method == 'POST':
        # Do NOT mark room as unavailable here.
        # Booking confirmation (final occupancy) must be done by owner.
        # We keep booking record and let owner approve later.
        # Optionally we can mark booking as 'user_confirmed' if you want to track:
        booking.user_confirmed = True if hasattr(booking, 'user_confirmed') else None
        booking.save()
        messages.success(request, 'ยืนยันการจองเรียบร้อยแล้ว ขณะนี้กรุณารอการอนุมัติจากเจ้าของหอ')
        return redirect('waiting_for_payment', booking_id=booking.id)

    return render(request, 'rooms/confirm_booking.html', {'booking': booking})


@login_required
def upload_payment_proof(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    if request.method == 'POST':
        # expecting a file field named 'proof'
        proof = request.FILES.get('proof')
        if not proof:
            messages.error(request, 'กรุณาแนบหลักฐานการโอน')
            return redirect('confirm_booking', booking_id=booking.id)
        booking.payment_proof = proof
        booking.is_paid = True
        booking.paid_at = timezone.now()
        booking.save()
        messages.success(request, 'อัปโหลดหลักฐานเรียบร้อยแล้ว กรุณารอเจ้าของอนุมัติ')
        return redirect('waiting_for_payment', booking_id=booking.id)
    return render(request, 'rooms/upload_payment_proof.html', {'booking': booking})


@login_required
def owner_confirm_booking(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id)
    # only owner of the room can approve
    if not hasattr(request.user, 'is_owner') or not request.user.is_owner or booking.room.owner != request.user:
        return HttpResponseForbidden('คุณไม่มีสิทธิ์อนุมัติการจองนี้')
    if request.method == 'POST':
        # เจ้าของอนุมัติหลังจากตรวจสอบหลักฐานการชำระเงิน
        booking.owner_approved = True
        booking.owner_approved_at = timezone.now()
        # การยืนยันขั้นสุดท้าย
        booking.is_confirmed = True
        booking.save()
        
        # ทำเครื่องหมายห้องว่าไม่ว่างหลังจากเจ้าของอนุมัติ
        room = booking.room
        room.is_available = False
        room.save()
        
        # ส่งอีเมล์หรือแจ้งเตือนผู้เช่าว่าได้รับการอนุมัติแล้ว (ถ้ามีระบบแจ้งเตือน)
        messages.success(request, 'อนุมัติการจองเรียบร้อยแล้ว ผู้เช่าสามารถเข้าพักได้')
        return redirect('room_list')
    return render(request, 'rooms/owner_confirm_booking.html', {'booking': booking})


@login_required
def owner_payments(request):
    # Owner dashboard: list bookings that have payment_proof uploaded but not yet approved
    if not hasattr(request.user, 'is_owner') or not request.user.is_owner:
        return HttpResponseForbidden('คุณไม่มีสิทธิ์เข้าถึงหน้านี้')
    pending = Booking.objects.filter(is_paid=True, owner_approved=False).order_by('-paid_at')
    total_pending_amount = sum(b.amount for b in pending)
    pending_with_proof = sum(1 for b in pending if b.payment_proof)
    context = {
        'pending': pending,
        'total_pending_amount': total_pending_amount,
        'pending_with_proof': pending_with_proof,
    }
    return render(request, 'rooms/owner_payments.html', context)


@login_required
def owner_moveouts(request):
    # show move-out requests for rooms belonging to the owner
    if not getattr(request.user, 'is_owner', False):
        return HttpResponseForbidden('คุณไม่มีสิทธิ์เข้าถึงหน้านี้')
    # MoveOutRequest objects where room.owner == request.user
    if request.method == 'POST':
        pid = request.POST.get('process_id')
        if pid:
            try:
                m = MoveOutRequest.objects.get(id=int(pid), room__owner=request.user)
                m.is_processed = True
                m.save()
                # notify tenant
                try:
                    from .models import Notification
                    Notification.objects.create(
                        recipient=m.tenant,
                        title=f"คำขอย้ายออกสำหรับห้อง {m.room.number} ถูกดำเนินการ",
                        message=f"เจ้าของหอได้ทำเครื่องหมายคำขอย้ายออกของคุณว่า 'ดำเนินการแล้ว' วันที่ {m.created_at.date()}",
                        url=reverse('my_bookings')
                    )
                except Exception:
                    pass
                messages.success(request, 'ทำเครื่องหมายคำขอย้ายออกว่าเสร็จเรียบร้อยแล้ว')
            except MoveOutRequest.DoesNotExist:
                messages.error(request, 'ไม่พบคำขอย้ายออกหรือคุณไม่มีสิทธิ์ดำเนินการ')
        return redirect('owner_moveouts')

    moveouts = MoveOutRequest.objects.filter(room__owner=request.user).order_by('-created_at')
    return render(request, 'rooms/owner_moveouts.html', {'moveouts': moveouts})


@login_required
def owner_notifications(request):
    if not getattr(request.user, 'is_owner', False):
        return HttpResponseForbidden('คุณไม่มีสิทธิ์เข้าถึงหน้านี้')
    # show notifications addressed to the owner and those the owner created
    notifs = Notification.objects.filter(
        Q(recipient=request.user) | Q(created_by=request.user),
        hidden=False
    ).order_by('-created_at')
    return render(request, 'rooms/owner_notifications.html', {'notifications': notifs})


@login_required
def weather_view(request):
    """Simple page that fetches current weather from OpenWeatherMap and displays it.

    Uses setting OPENWEATHER_API_KEY. By default queries Bangkok (lat/lon) unless 'q' param passed.
    """
    api_key = getattr(settings, 'OPENWEATHER_API_KEY', None)
    context = {'weather': None, 'error': None}
    if not api_key:
        context['error'] = 'API key for OpenWeatherMap not configured'
        return render(request, 'weather.html', context)

    # support q (city) or lat/lon and units (metric/imperial)
    q = request.GET.get('q', '').strip()
    lat = request.GET.get('lat')
    lon = request.GET.get('lon')
    units = request.GET.get('units', request.GET.get('u', 'metric'))
    if units not in ('metric', 'imperial'):
        units = 'metric'

    cache_key = f"{q}|{units}".lower()
    now = datetime.datetime.now(datetime.timezone.utc)
    cached = WEATHER_CACHE.get(cache_key)
    if cached:
        fetched_at, cached_data = cached
        age = (now - fetched_at).total_seconds()
        if age < WEATHER_CACHE_TTL:
            # use cached
            context.update(cached_data)
            context['cached'] = True
            return render(request, 'weather.html', context)

    params = {'appid': api_key, 'units': units, 'lang': 'th'}
    if lat and lon:
        params.update({'lat': lat, 'lon': lon})
    else:
        # default to city query if provided, otherwise Bangkok
        params['q'] = q or 'Bangkok'
    try:
        resp = requests.get('https://api.openweathermap.org/data/2.5/weather', params=params, timeout=6)
        if resp.status_code != 200:
            context['error'] = f"ขอข้อมูลล้มเหลว: {resp.status_code} {resp.text}"
            return render(request, 'weather.html', context)
        data = resp.json()

        # forecast (5 day / 3h)
        fresp = requests.get('https://api.openweathermap.org/data/2.5/forecast', params=params, timeout=6)
        forecast = None
        if fresp.status_code == 200:
            fdata = fresp.json()
            # take next 5 forecast points (3-hour intervals)
            forecast = []
            for item in fdata.get('list', [])[:5]:
                ts = item.get('dt')
                dt = datetime.datetime.utcfromtimestamp(ts)
                forecast.append({
                    'dt_text': item.get('dt_txt'),
                    'temp': item.get('main', {}).get('temp'),
                    'desc': item.get('weather', [{}])[0].get('description', ''),
                    'icon': item.get('weather', [{}])[0].get('icon'),
                })

        tz_offset = data.get('timezone', 0)  # seconds
        def fmt_ts(ts):
            try:
                return datetime.datetime.utcfromtimestamp(ts + tz_offset).strftime('%Y-%m-%d %H:%M')
            except Exception:
                return ''

        icon = data.get('weather', [{}])[0].get('icon')
        icon_url = f"https://openweathermap.org/img/wn/{icon}@2x.png" if icon else None

        sunrise = data.get('sys', {}).get('sunrise')
        sunset = data.get('sys', {}).get('sunset')

        weather = {
            'location': f"{data.get('name')}, {data.get('sys', {}).get('country')}",
            'description': data.get('weather', [{}])[0].get('description', ''),
            'temp': data.get('main', {}).get('temp'),
            'feels_like': data.get('main', {}).get('feels_like'),
            'humidity': data.get('main', {}).get('humidity'),
            'wind_speed': data.get('wind', {}).get('speed'),
            'icon_url': icon_url,
            'sunrise': fmt_ts(sunrise) if sunrise else None,
            'sunset': fmt_ts(sunset) if sunset else None,
            'forecast': forecast,
            'raw': data,
        }
        last_updated = now.strftime('%Y-%m-%d %H:%M UTC')
        cached_data = {'weather': weather, 'last_updated': last_updated, 'units': units}
        WEATHER_CACHE[cache_key] = (now, cached_data)
        context.update(cached_data)
    except Exception as e:
        context['error'] = str(e)
    return render(request, 'weather.html', context)


@login_required
def owner_notification_create(request):
    if not getattr(request.user, 'is_owner', False):
        return HttpResponseForbidden('คุณไม่มีสิทธิ์เข้าถึงหน้านี้')
    tenants = User.objects.filter(bookings__room__owner=request.user, bookings__is_confirmed=True).distinct()
    if request.method == 'POST':
        form = OwnerNotificationForm(request.POST)
        form.fields['recipient'].queryset = tenants
        if form.is_valid():
            n = form.save(commit=False)
            n.created_by = request.user
            n.save()
            try:
                import logging
                logging.getLogger(__name__).info('Owner created notification id=%s recipient=%s', n.id, n.recipient.email)
            except Exception:
                pass
            messages.success(request, 'ส่งการแจ้งเตือนไปยังผู้เช่าเรียบร้อย')
            return redirect('owner_notifications')
    else:
        form = OwnerNotificationForm()
        form.fields['recipient'].queryset = tenants
    return render(request, 'rooms/owner_notification_form.html', {'form': form, 'action': 'สร้าง'})


@login_required
def owner_notification_test(request):
    # This test endpoint has been disabled to prevent accidental test notifications from owners.
    return HttpResponseForbidden('ฟีเจอร์ทดสอบการแจ้งเตือนได้ถูกปิดโดยผู้ดูแลระบบ')


@login_required
def owner_notification_edit(request, notif_id):
    if not getattr(request.user, 'is_owner', False):
        return HttpResponseForbidden('คุณไม่มีสิทธิ์เข้าถึงหน้านี้')
    n = get_object_or_404(Notification, id=notif_id)
    tenants = User.objects.filter(bookings__room__owner=request.user, bookings__is_confirmed=True).distinct()
    if request.method == 'POST':
        form = OwnerNotificationForm(request.POST, instance=n)
        form.fields['recipient'].queryset = tenants
        if form.is_valid():
            nb = form.save(commit=False)
            nb.created_by = request.user
            nb.save()
            messages.success(request, 'อัปเดตการแจ้งเตือนเรียบร้อย')
            return redirect('owner_notifications')
    else:
        form = OwnerNotificationForm(instance=n)
        form.fields['recipient'].queryset = tenants
    return render(request, 'rooms/owner_notification_form.html', {'form': form, 'action': 'แก้ไข'})


@login_required
def owner_notification_delete(request, notif_id):
    if not getattr(request.user, 'is_owner', False):
        return HttpResponseForbidden('คุณไม่มีสิทธิ์เข้าถึงหน้านี้')
    n = get_object_or_404(Notification, id=notif_id)
    if request.method == 'POST':
        # soft-delete: mark hidden so owner no longer sees it but record remains
        n.hidden = True
        n.save()
        messages.success(request, 'ซ่อนการแจ้งเตือนแล้ว (ข้อมูลยังอยู่ในระบบ)')
        return redirect('owner_notifications')
    return render(request, 'rooms/owner_notification_confirm_delete.html', {'notification': n})


@login_required
def notification_mark_read(request, notif_id):
    # fetch notification that either belongs to this user (recipient) or was created by them
    n = get_object_or_404(Notification, Q(recipient=request.user) | Q(created_by=request.user), id=notif_id)
    n.is_read = True
    n.save()
    if n.url:
        return redirect(n.url)
    # owners go to owner list, tenants to their notifications page
    if getattr(request.user, 'is_owner', False):
        return redirect('owner_notifications')
    return redirect('notifications')


@login_required
def notifications_list(request):
    """General notifications page for any logged-in user (tenant or owner)."""
    notifs = request.user.notifications.filter(hidden=False).order_by('-created_at')
    return render(request, 'rooms/notifications.html', {'notifications': notifs})


@login_required
def notifications_delete_selected(request):
    """Delete multiple notifications selected by the user.

    Expect POST with 'selected' parameter containing notification IDs (comma-separated or multiple values).
    Only notifications that belong to request.user will be deleted.
    """
    if request.method != 'POST':
        return HttpResponseForbidden('Method not allowed')
    # collect selected ids
    ids = request.POST.getlist('selected') or request.POST.get('selected', '')
    if isinstance(ids, str):
        ids = [s for s in ids.split(',') if s.strip()]
    # convert to ints safely
    valid_ids = []
    for s in ids:
        try:
            valid_ids.append(int(s))
        except Exception:
            continue
    if not valid_ids:
        messages.error(request, 'กรุณาเลือกการแจ้งเตือนที่ต้องการลบ')
        # owners go back to owner_notifications, tenants to notifications
        if getattr(request.user, 'is_owner', False):
            return redirect('owner_notifications')
        return redirect('notifications')

    # soft-delete only those that belong to this user (mark hidden=True)
    qs = request.user.notifications.filter(id__in=valid_ids)
    deleted_count = qs.count()
    qs.update(hidden=True)
    messages.success(request, f'ซ่อนการแจ้งเตือนแล้ว {deleted_count} รายการ (ข้อมูลยังอยู่ในระบบ)')
    if getattr(request.user, 'is_owner', False):
        return redirect('owner_notifications')
    return redirect('notifications')

@login_required
def my_bookings(request):
    """
    แสดงรายการการจองของผู้ใช้ (tenant) ทั้งหมด
    - ลิงก์ไปหน้ารอการชำระ / รอการอนุมัติ ตามสถานะของแต่ละ booking
    """
    bookings = list(Booking.objects.filter(user=request.user).order_by('-created_at'))
    # annotate whether a MoveOutRequest exists for this booking's room and tenant
    for b in bookings:
        try:
            b.has_moveout = MoveOutRequest.objects.filter(room=b.room, tenant=request.user).exists()
        except Exception:
            b.has_moveout = False
    return render(request, 'rooms/my_bookings.html', {'bookings': bookings})

@login_required
def owner_decline_booking(request, booking_id):
    """
    Owner declines a booking: release the room and mark booking not confirmed.
    """
    booking = get_object_or_404(Booking, id=booking_id)
    # only owner of the room can decline
    if not hasattr(request.user, 'is_owner') or not request.user.is_owner or booking.room.owner != request.user:
        return HttpResponseForbidden('คุณไม่มีสิทธิ์ปฏิเสธการจองนี้')
    if request.method == 'POST':
        # ปฏิเสธการจอง
        booking.owner_approved = False
        booking.is_confirmed = False
        booking.owner_approved_at = timezone.now()  # บันทึกเวลาที่ปฏิเสธ
        booking.save()
        
        # ห้องควรจะยังว่างอยู่แล้ว แต่เพื่อความแน่ใจ
        room = booking.room
        room.is_available = True
        room.save()
        
        messages.success(request, 'ปฏิเสธการจองแล้ว ห้องพร้อมให้จองใหม่')
        return redirect('owner_payments')
    return render(request, 'rooms/owner_decline_booking.html', {'booking': booking})
