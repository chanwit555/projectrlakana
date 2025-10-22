from django.db.models.signals import post_save
from django.dispatch import receiver
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.conf import settings
from .models import Notification
import logging
import os
import json
from django.utils import timezone

# try to import line push helper if available
try:
    from line_api.utils import push_text
except Exception:
    push_text = None

requests = None



logger = logging.getLogger(__name__)


def _send_via_brevo_api(api_key, from_email, to_email, subject, text_body, html_body):
    """Send email through Brevo HTTP API as a fallback when SMTP fails.

    Returns (True, None) on success, or (False, error_message) on failure.
    """
    if not api_key:
        logger.debug('No BREVO_API_KEY provided, skipping Brevo API fallback')
        return False
    global requests
    if requests is None:
        try:
            import requests as _requests
            requests = _requests
        except Exception:
            logger.warning('requests library not available; cannot use Brevo API fallback')
            return False, 'requests library not installed in Python environment'

    url = 'https://api.brevo.com/v3/smtp/email'
    headers = {
        'accept': 'application/json',
        'content-type': 'application/json',
        'api-key': api_key,
    }
    payload = {
        'sender': {'email': from_email},
        'to': [{'email': to_email}],
        'subject': subject,
        'htmlContent': html_body,
        'textContent': text_body,
    }

    try:
        resp = requests.post(url, headers=headers, data=json.dumps(payload), timeout=10)
        if 200 <= resp.status_code < 300:
            logger.info('Brevo API fallback email sent to %s (status=%s)', to_email, resp.status_code)
            return True, None
        else:
            body = resp.text if hasattr(resp, 'text') else str(resp)
            msg = f'status={resp.status_code} body={body}'
            logger.warning('Brevo API fallback failed for %s: %s', to_email, msg)
            return False, msg
    except Exception as exc:
        logger.exception('Exception when calling Brevo API fallback: %s', exc)
        return False, str(exc)


def send_notification_email_instance(instance):
    """Send email for a Notification instance and return (ok: bool, error_message: str|None).

    This is importable from views so callers can get immediate feedback.
    """
    recipient = instance.recipient
    recipient_email = getattr(recipient, 'email', None)
    if not recipient_email:
        msg = 'recipient has no email'
        logger.info('Notification created but recipient has no email: %s', recipient)


        return False, msg

    subject = f"[หอพักลักขณา] {instance.title}"
    context = {
        'user': recipient,
        'notification': instance,
    }
    text_body = render_to_string('email/notification_email.txt', context)
    html_body = render_to_string('email/notification_email.html', context)
    from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', 'no-reply@localhost')

    # Prefer Brevo HTTP API when a key is available. If it fails, fall back to Django EMAIL_BACKEND.
    brevo_key = os.environ.get('BREVO_API_KEY') or os.environ.get('BREVO_APIKEY') or os.environ.get('BREVO_API')
    if brevo_key:
        sent, brevo_err = _send_via_brevo_api(brevo_key, from_email, recipient_email, subject, text_body, html_body)
        if sent:
            return True, None
        # If explicit environment var BREVO_FORCE_API is set to truthy, do not attempt SMTP fallback
        if os.environ.get('BREVO_FORCE_API', '').lower() in ('1', 'true', 'yes'):
            return False, f'Brevo API failed: {brevo_err}'
        # otherwise log and fall through to try Django EMAIL_BACKEND
        logger.warning('Brevo API primary send failed for %s, will try Django EMAIL_BACKEND: %s', recipient_email, brevo_err)

    # Build and send via configured Django EMAIL_BACKEND (SMTP, console, etc.)
    msg = EmailMultiAlternatives(subject, text_body, from_email, [recipient_email])
    msg.attach_alternative(html_body, 'text/html')
    headers = {
        'Importance': 'High',
        'X-Priority': '1',
        'Reply-To': from_email,
    }
    if getattr(settings, 'DEFAULT_FROM_EMAIL', None):
        headers['List-Unsubscribe'] = f"<mailto:{settings.DEFAULT_FROM_EMAIL}?subject=unsubscribe>"
    msg.extra_headers = headers

    try:
        msg.send(fail_silently=False)
        logger.info('Notification email sent to %s via Django EMAIL_BACKEND', recipient_email)
        return True, None
    except Exception as exc:
        logger.exception('Primary send (Django EMAIL_BACKEND) failed for %s: %s', recipient_email, exc)
        # If Brevo key exists and we haven't successfully used it above, attempt Brevo as a fallback
        if brevo_key:
            sent, brevo_err = _send_via_brevo_api(brevo_key, from_email, recipient_email, subject, text_body, html_body)
            if sent:
                return True, None
            return False, f'Django EMAIL_BACKEND failed and Brevo fallback failed: {brevo_err}'
        return False, str(exc)


@receiver(post_save, sender=Notification)
def send_notification_email(sender, instance, created, **kwargs):
    """Send an email (plain text + HTML) to the recipient when a Notification is created.

    - Try Django's configured EMAIL_BACKEND (usually SMTP). If that fails and a BREVO_API_KEY
      is set in the environment, attempt to send via Brevo HTTP API as a fallback.
    - Logs are written with subject and recipient for troubleshooting.
    """
    if not created:
        return

    # Skip sending from post_save when view intentionally suppresses automatic send
    if getattr(instance, '_suppress_signal_send', False):
        logger.debug('post_save: skipping email send for Notification id=%s (suppressed by creator)', getattr(instance, 'id', None))
        return

    recipient = instance.recipient
    recipient_email = getattr(recipient, 'email', None)
    if not recipient_email:
        logger.info('Notification created but recipient has no email: %s', recipient)
        return

    subject = f"[หอพักลักขณา] {instance.title}"
    context = {
        'user': recipient,
        'notification': instance,
    }
    text_body = render_to_string('email/notification_email.txt', context)
    html_body = render_to_string('email/notification_email.html', context)
    from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', 'no-reply@localhost')

    # Log intent to send
    logger.info('Sending notification email to %s (subject=%s)', recipient_email, subject)

    # Build the message
    msg = EmailMultiAlternatives(subject, text_body, from_email, [recipient_email])
    msg.attach_alternative(html_body, 'text/html')

    # Add headers to improve deliverability and provide unsubscribe option
    headers = {
        'Importance': 'High',
        'X-Priority': '1',
        'Reply-To': from_email,
    }
    if getattr(settings, 'DEFAULT_FROM_EMAIL', None):
        headers['List-Unsubscribe'] = f"<mailto:{settings.DEFAULT_FROM_EMAIL}?subject=unsubscribe>"
    msg.extra_headers = headers
    logger.debug('Email headers: %s', headers)

    # Try sending via configured backend (SMTP or console)
    try:
        msg.send(fail_silently=False)
        logger.info('Notification email sent to %s via Django EMAIL_BACKEND', recipient_email)
        return
    except Exception as exc:
        logger.exception('Primary send (Django EMAIL_BACKEND) failed for %s: %s', recipient_email, exc)

    # Fallback: try Brevo HTTP API if available
    brevo_key = os.environ.get('BREVO_API_KEY') or os.environ.get('BREVO_APIKEY') or os.environ.get('BREVO_API')
    if brevo_key:
        sent = _send_via_brevo_api(brevo_key, from_email, recipient_email, subject, text_body, html_body)
        if sent:
            return

    # Also try to send LINE push if configured and recipient has a linked LINE account
    try:
        # find LineUser for this recipient (if any)
        if push_text is not None:
            # attempt to find line ids linked to this user (by email/username in LineUser.user)
            from line_api.models import LineUser
            line_users = LineUser.objects.filter(user=recipient, subscribed=True)
            for lu in line_users:
                try:
                    ok, resp = push_text(lu.line_id, f"📢 {instance.title}\n{instance.message}")
                    logger.info('LINE push to %s (user=%s) result=%s', lu.line_id, recipient, ok)
                except Exception:
                    logger.exception('Failed to push LINE message to %s', lu.line_id)
    except Exception:
        logger.exception('LINE push path failed')

    logger.error('All attempts to send notification email to %s failed', recipient_email)
