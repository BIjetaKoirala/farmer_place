from django.contrib import admin

from .models import Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "farm_name", "is_verified")
    list_filter = ("role", "is_verified")
    list_editable = ("is_verified",)