from django.contrib import admin

from .models import Produce


@admin.register(Produce)
class ProduceAdmin(admin.ModelAdmin):
    list_display = ("name", "farmer", "category", "price", "unit", "is_available")
    list_filter = ("category", "is_available")
    search_fields = ("name", "farmer__username")