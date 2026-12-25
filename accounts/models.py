from datetime import timedelta

from django.conf import settings
from django.contrib.auth.hashers import check_password
from django.db import models
from django.utils import timezone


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
    farm_photo = models.ImageField(upload_to="farms/", blank=True)
    farm_logo = models.ImageField(upload_to="logos/", blank=True)
    verification_document = models.FileField(upload_to="verification/", blank=True)
    is_verified = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.user.username} ({self.role})"


class Notification(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications"
    )
    message = models.CharField(max_length=255)
    link = models.CharField(max_length=255, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user.username}: {self.message}"


class Message(models.Model):
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sent_messages"
    )
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="received_messages"
    )
    body = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.sender.username} -> {self.recipient.username}"


class PasswordResetOTP(models.Model):
    MAX_ATTEMPTS = 5
    LIFETIME_MINUTES = 10

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reset_codes"
    )
    code_hash = models.CharField(max_length=128)
    created_at = models.DateTimeField(auto_now_add=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    used = models.BooleanField(default=False)

    def is_valid(self):
        expires = self.created_at + timedelta(minutes=self.LIFETIME_MINUTES)
        return (not self.used) and self.attempts < self.MAX_ATTEMPTS and timezone.now() < expires

    def matches(self, code):
        return check_password(code, self.code_hash)

    def __str__(self):
        return f"Reset code for {self.user.username}"