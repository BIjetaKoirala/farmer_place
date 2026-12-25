from django.conf import settings
from django.db import models

from marketplace.models import Produce


class Order(models.Model):
    PAYMENT_CHOICES = [
        ("cod", "Cash on delivery"),
        ("qr", "QR payment (simulated)"),
        ("esewa", "eSewa (simulated)"),
    ]
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("confirmed", "Confirmed"),
        ("delivered", "Delivered"),
        ("cancelled", "Cancelled"),
    ]

    buyer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="orders"
    )
    full_name = models.CharField(max_length=120)
    phone = models.CharField(max_length=20)
    address = models.TextField()
    payment_method = models.CharField(max_length=10, choices=PAYMENT_CHOICES, default="cod")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="pending")
    total = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Order #{self.pk} by {self.buyer.username}"

    def restock(self):
        """Give the ordered quantities back to the produce listings."""
        for item in self.items.select_related("produce"):
            produce = item.produce
            if produce is not None:
                produce.quantity += item.quantity
                produce.is_available = True
                produce.save()


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    produce = models.ForeignKey(Produce, on_delete=models.SET_NULL, null=True, blank=True)
    farmer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="sold_items",
    )
    name = models.CharField(max_length=120)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    quantity = models.PositiveIntegerField()
    free_quantity = models.PositiveIntegerField(default=0)
    unit = models.CharField(max_length=20)

    @property
    def subtotal(self):
        return self.price * (self.quantity - self.free_quantity)

    def __str__(self):
        return f"{self.quantity} x {self.name}"


from . import signals  