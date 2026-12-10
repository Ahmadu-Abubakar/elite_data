# send email infrastructure 
# core/email_service.py
from accounts.exception_handler import EmailDeliveryError
import logging

from django.conf import settings
from django.core.mail import send_mail


logger = logging.getLogger(__name__)

def send_email(*, recipient, subject, body):
    try:
        send_mail(
            subject=subject,
            message=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient],
            fail_silently=False,
        )

    except Exception as exc:
        logger.exception("Email delivery failed")
        raise EmailDeliveryError(
            "Unable to deliver email."
        ) from exc