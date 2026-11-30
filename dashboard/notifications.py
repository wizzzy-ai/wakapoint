import logging
import smtplib

from django.core.mail import send_mail
from django.db import transaction

from .models import Notification


logger = logging.getLogger(__name__)


def create_notification(recipient, title, message, target_url=''):
    notification = Notification.objects.create(
        recipient=recipient,
        title=title,
        message=message,
        target_url=target_url,
    )
    transaction.on_commit(lambda: _send_email(recipient, title, message))
    return notification


def _send_email(recipient, title, message):
    try:
        sent = send_mail(
            subject=title,
            message=message,
            from_email=None,
            recipient_list=[recipient.email],
            fail_silently=False,
        )
    except (OSError, smtplib.SMTPException):
        logger.exception('Could not send booking notification email.')
        return
    if sent != 1:
        logger.error('Email backend did not send a booking notification.')
