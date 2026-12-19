from .models import Notification


def notify(user, text, link=""):
    if user is None:
        return
    Notification.objects.create(user=user, message=text, link=link)