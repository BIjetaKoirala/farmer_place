from .models import Message, Notification


def counts(request):
    if request.user.is_authenticated:
        return {
            "unread_notifications": Notification.objects.filter(
                user=request.user, is_read=False
            ).count(),
            "unread_messages": Message.objects.filter(
                recipient=request.user, is_read=False
            ).count(),
        }
    return {}