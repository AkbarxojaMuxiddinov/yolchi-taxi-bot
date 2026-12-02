from django.contrib import admin

from .models import Customer


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = (
        "full_name",
        "phone_number",
        "telegram_id",
        "language",
        "created_at",
    )
    search_fields = ("full_name", "phone_number", "telegram_id")
    list_filter = ("language",)
    readonly_fields = ("telegram_id", "created_at")
