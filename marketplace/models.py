from django.conf import settings
from django.db import models


class Produce(models.Model):
    CATEGORY_CHOICES = [
        ("vegetable", "Vegetable"),
        ("fruit", "Fruit"),
        ("grain", "Grain"),
        ("dairy", "Dairy"),
        ("other", "Other"),
    ]

    farmer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="produce"
    )
    name = models.CharField(max_length=120)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default="vegetable")
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    unit = models.CharField(max_length=20, default="kg")
    quantity = models.PositiveIntegerField(default=1)
    image = models.ImageField(upload_to="produce/", blank=True)
    harvest_date = models.DateField(null=True, blank=True)
    growing_method = models.CharField(max_length=120, blank=True)
    is_available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} by {self.farmer.username}"


class Review(models.Model):
    farmer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews_received"
    )
    buyer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews_written"
    )
    rating = models.PositiveSmallIntegerField(choices=[(i, str(i)) for i in range(1, 6)])
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("farmer", "buyer")
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.buyer.username} -> {self.farmer.username}: {self.rating}/5"


class ReferencePrice(models.Model):
    name = models.CharField(max_length=120)
    unit = models.CharField(max_length=20, default="kg")
    price = models.DecimalField(max_digits=8, decimal_places=2)
    source = models.CharField(
        max_length=160, blank=True,
        help_text="Where this price comes from, for example the published wholesale market rate.",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("name", "unit")
        ordering = ["name"]

    def __str__(self):
        return f"{self.name}: Rs. {self.price} per {self.unit}"