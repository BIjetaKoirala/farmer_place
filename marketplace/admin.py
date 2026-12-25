from django.contrib import admin

from .models import Produce, ReferencePrice, Review


@admin.register(Produce)
class ProduceAdmin(admin.ModelAdmin):
    list_display = ("name", "farmer", "category", "price", "unit", "is_available")
    list_filter = ("category", "is_available")
    search_fields = ("name", "farmer__username")


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("farmer", "buyer", "rating", "created_at")
    list_filter = ("rating",)


@admin.register(ReferencePrice)
class ReferencePriceAdmin(admin.ModelAdmin):
    list_display = ("name", "unit", "price", "source", "updated_at")
    list_editable = ("price",)
    search_fields = ("name",)