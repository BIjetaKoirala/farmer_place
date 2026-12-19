from django.contrib import admin

from .models import Produce, Review


@admin.register(Produce)
class ProduceAdmin(admin.ModelAdmin):
    list_display = ("name", "farmer", "category", "price", "unit", "is_available")
    list_filter = ("category", "is_available")
    search_fields = ("name", "farmer__username")


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("farmer", "buyer", "rating", "created_at")
    list_filter = ("rating",)