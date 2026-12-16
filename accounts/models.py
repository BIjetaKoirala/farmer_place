from django.db import models
from django.conf import settings
from django.db import models


class Profile(models.Model):
    ROLE_CHOICES = [("farmer", "Farmer"), ("buyer", "Buyer")]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile"
    )
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default="buyer")
    phone = models.CharField(max_length=20, blank=True)
    farm_name = models.CharField(max_length=120, blank=True)
    farm_location = models.CharField(max_length=255, blank=True)
    farming_practices = models.TextField(blank=True)
    is_verified = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.user.username} ({self.role})"

# Create your models here.
