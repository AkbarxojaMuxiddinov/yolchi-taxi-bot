from urllib.error import HTTPError,URLError
from django.contrib import admin, messages
from pydantic.experimental import missing_sentinel

from .models import Order
from .services import send_order_to_driver
from decimal import Decimal
from django.db.models import Sum

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "customer",
        "driver",
        "tariff",
        "status",
        "created_at",
    )
    list_filter = ("status", "tariff")
    search_fields = ("customer__full_name", "customer__phone_number")
    readonly_fields = ("created_at",)
    actions = ["notify_driver", "show_statistics"]

    @admin.action(description="Haydovchiga yuborish")
    def notify_driver(self, request, queryset):
        orders = queryset.select_related("driver", "tariff")
        for order in orders:
            if (
                    order.driver_id is None
                    or not order.driver.is_active
                    or order.status != Order.Status.WAITING
            ):
                self.message_user(
                    request,
                    f"#{order.id}: faol haydovchi va kutilmoqda holati kerak",
                    level= messages.WARNING,
                )
                continue

            try:
                send_order_to_driver(order)
            except (HTTPError, URLError,TimeoutError,ValueError):
                self.message_user(
                    request,
                    f"#{order.id}: yuborilmadi. Token, internet va "
                    "haydovchining botga /start yuborganini tekshiring.",
                    level=messages.ERROR,
                )

            else:
                self.message_user(
                    request,
                    f"#{order.id}: haydovchiga yuborildi.",
                    level=messages.SUCCESS,
                )

    @admin.action(description="Tanlangan buyurtmalar statistikasi")
    def show_statistics(self,request,queryset):
        completed = queryset.filter(status=Order.Status.COMPLETED)

        total = completed.aggregate(
            total=Sum("total_price")
        )["total"] or Decimal("0")

        missing_price = completed.filter(total_price__isnull=True).count()
        cancelled = queryset.filter(status=Order.Status.CANCELLED).count()

        self.message_user(
            request,
            f"Tanlangan buyurtmalar: {queryset.count()} ta. "
            f"Tugallangan: {completed.count()} ta. "
            f"Bekor qilingan: {cancelled} ta. "
            f"Tugallangan buyurtmalar summasi: {total:,.0f} so‘m. "
            f"Narxi hisoblanmagan tugallangan buyurtmalar: {missing_price} ta.",
            level=messages.INFO,
        )
