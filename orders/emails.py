from django.conf import settings
from django.core.mail import send_mail


def _lines(order):
    rows = []
    for item in order.items.all():
        line = f"- {item.name}: {item.quantity} {item.unit}"
        if item.free_quantity:
            line += f" ({item.free_quantity} {item.unit} free)"
        line += f" - Rs. {item.subtotal}"
        rows.append(line)
    return "\n".join(rows)


def send_order_placed(order):
    buyer = order.buyer
    if not buyer.email:
        return
    subject = f"Your order #{order.pk} has been placed"
    message = (
        f"Hi {order.full_name or buyer.username},\n\n"
        f"Thank you for your order. Order #{order.pk} has been placed.\n\n"
        f"Your order:\n{_lines(order)}\n\n"
        f"Total: Rs. {order.total}\n"
        f"Delivery address: {order.address}\n\n"
        f"The farmer will confirm it soon, and we will email you again.\n\n"
        f"Farmer's Marketplace"
    )
    send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [buyer.email], fail_silently=True)


def send_order_confirmed(order):
    buyer = order.buyer
    if not buyer.email:
        return
    subject = f"Your order #{order.pk} has been confirmed"
    message = (
        f"Hi {order.full_name or buyer.username},\n\n"
        f"Good news! Your order #{order.pk} has been confirmed by the farmer.\n\n"
        f"Your order:\n{_lines(order)}\n\n"
        f"Total: Rs. {order.total}\n"
        f"Delivery address: {order.address}\n\n"
        f"You will receive your order in 2 to 3 days.\n\n"
        f"Thank you for buying directly from Nepalese farmers.\n"
        f"Farmer's Marketplace"
    )
    send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [buyer.email], fail_silently=True)