import json
import base64
import hmac
import hashlib
from django.conf import settings
from django.http import HttpResponse, JsonResponse, HttpResponseForbidden
from django.views.decorators.csrf import csrf_exempt
from .models import LineUser
from rooms.models import Notification
from .utils import get_profile, push_text
import logging

logger = logging.getLogger(__name__)


def check_api_key(request):
    key = getattr(settings, 'LINE_API_KEY', None)
    if key is None:
        return True
    return request.META.get('HTTP_X_API_KEY') == key


@csrf_exempt
def webhook(request):
    # signature verification
    secret = getattr(settings, 'LINE_CHANNEL_SECRET', None) or None
    if secret:
        sig = request.META.get('HTTP_X_LINE_SIGNATURE', '')
        body = request.body
        expected = base64.b64encode(hmac.new(secret.encode('utf-8'), body, hashlib.sha256).digest()).decode()
        if not hmac.compare_digest(sig, expected):
            return HttpResponseForbidden('invalid signature')

    if request.method != 'POST':
        return HttpResponse(status=405)
    data = json.loads(request.body.decode('utf-8'))
    events = data.get('events', [])
    for ev in events:
        et = ev.get('type')
        if et == 'follow':
            uid = ev['source'].get('userId')
            profile = get_profile(uid)
            display = profile.get('displayName')
            LineUser.objects.update_or_create(line_id=uid, defaults={'display_name': display, 'subscribed': True})
            # reply message not implemented here
        elif et == 'unfollow':
            uid = ev['source'].get('userId')
            LineUser.objects.filter(line_id=uid).update(subscribed=False)
        elif et == 'message':
            uid = ev['source'].get('userId')
            msg = ev['message']
            if msg.get('type') == 'text':
                text = msg.get('text','').strip()
                if text == 'ยืนยันรับแจ้งเตือน':
                    LineUser.objects.update_or_create(line_id=uid, defaults={'subscribed': True})
                elif text == 'ไม่รับแจ้งเตือน':
                    LineUser.objects.update_or_create(line_id=uid, defaults={'subscribed': False})
    return HttpResponse('OK')


def subscribers(request):
    if not check_api_key(request):
        return HttpResponseForbidden()
    u = list(LineUser.objects.filter(subscribed=True).values_list('line_id', flat=True))
    return JsonResponse(u, safe=False)


def pending_notifications(request):
    if not check_api_key(request):
        return HttpResponseForbidden()
    # Example: return notifications created today and not read
    from django.utils import timezone
    today = timezone.localdate()
    qs = Notification.objects.filter(created_at__date=today)
    out = []
    for n in qs:
        out.append({'id': n.id, 'message': n.message, 'title': n.title})
    return JsonResponse(out, safe=False)


@csrf_exempt
def sync_user(request):
    """POST /line/users/  payload: { user_id, display_name }
    Creates or updates a LineUser record (no auth required if LINE_API_KEY not set, otherwise X-API-KEY must match)
    """
    if not check_api_key(request):
        return HttpResponseForbidden()
    if request.method != 'POST':
        return HttpResponse(status=405)
    try:
        data = json.loads(request.body.decode('utf-8'))
        user_id = data.get('user_id') or data.get('userId') or data.get('userId')
        display = data.get('display_name') or data.get('displayName') or ''
        if not user_id:
            return JsonResponse({'ok': False, 'error': 'missing user_id'}, status=400)
        obj, created = LineUser.objects.update_or_create(line_id=user_id, defaults={'display_name': display})
        return JsonResponse({'ok': True, 'created': created})
    except Exception as exc:
        logger.exception('sync_user error')
        return JsonResponse({'ok': False, 'error': str(exc)}, status=500)


@csrf_exempt
def update_user(request, line_id):
    """PUT /line/users/<line_id>/  payload: { subscribed: true/false, display_name: ... }"""
    if not check_api_key(request):
        return HttpResponseForbidden()
    if request.method not in ('PUT', 'POST'):
        return HttpResponse(status=405)
    try:
        data = json.loads(request.body.decode('utf-8'))
        subscribed = data.get('subscribed')
        display = data.get('display_name') or data.get('displayName')
        obj, created = LineUser.objects.update_or_create(line_id=line_id, defaults={
            **({'subscribed': bool(subscribed)} if subscribed is not None else {}),
            **({'display_name': display} if display is not None else {}),
        })
        return JsonResponse({'ok': True, 'created': created})
    except Exception as exc:
        logger.exception('update_user error')
        return JsonResponse({'ok': False, 'error': str(exc)}, status=500)


@csrf_exempt
def mark_notification_sent(request, pk):
    """POST /notifications/<pk>/mark_sent/  - marks Notification.is_read = True"""
    if not check_api_key(request):
        return HttpResponseForbidden()
    if request.method != 'POST':
        return HttpResponse(status=405)
    try:
        n = Notification.objects.get(pk=pk)
        n.is_read = True
        n.save()
        return JsonResponse({'ok': True})
    except Notification.DoesNotExist:
        return JsonResponse({'ok': False}, status=404)
    except Exception as exc:
        logger.exception('mark_notification_sent error')
        return JsonResponse({'ok': False, 'error': str(exc)}, status=500)
