from django.contrib.auth.tokens import default_token_generator
from django.urls import reverse
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from django.template.loader import render_to_string
from django.core.mail import send_mail
from django.conf import settings


def send_verification_email(request, user):
    """Send a verification email to a newly registered user.

    Builds a tokenized verification link and sends a plain-text email using
    the configured email backend. Raising exceptions is left to the caller
    to decide (signup flow catches exceptions to avoid blocking signup).
    """
    token = default_token_generator.make_token(user)
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    verify_url = request.build_absolute_uri(
        reverse('accounts:verify_email', args=[uid, token])
    )
    context = {
        'user': user,
        'verify_url': verify_url,
    }
    subject = 'ยืนยันอีเมลสำหรับ หอพักลักขณา'
    message = render_to_string('email/verify_email.txt', context)
    send_mail(
        subject,
        message,
        getattr(settings, 'DEFAULT_FROM_EMAIL', 'no-reply@localhost'),
        [user.email],
        fail_silently=False,
    )
