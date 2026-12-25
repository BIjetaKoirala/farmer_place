from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from .emails import send_order_confirmed
from .models import Order


@receiver(pre_save, sender=Order)
def remember_old_status(sender, instance, **kwargs):
    if instance.pk:
        instance._old_status = (
            Order.objects.filter(pk=instance.pk).values_list("status", flat=True).first()
        )
    else:
        instance._old_status = None


@receiver(post_save, sender=Order)
def email_when_confirmed(sender, instance, created, **kwargs):
    if not created and instance.status == "confirmed" and instance._old_status != "confirmed":
        send_order_confirmed(instance)