from .models import Notification


def unread_notification_count(request):
    user = request.user
    if not user.is_authenticated:
        return {'unread_notification_count': 0}
    return {
        'unread_notification_count': Notification.objects.filter(
            recipient=user,
            is_read=False,
        ).count(),
    }
