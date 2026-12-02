from django.contrib import admin

from .models import Tariff

@admin.register(Tariff)
class TariffAdmin(admin.ModelAdmin):
    list_display = ("name", "starting_price", "price_per_km", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name",)
