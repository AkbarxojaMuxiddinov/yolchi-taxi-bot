from django.db import models

from customers.models import Customer


class Order(models.Model):
    class Status(models.TextChoices):
        WAITING = "waiting", "Kutilmoqda"
        ASSIGNED = "assigned", "Haydovchi biriktirildi"
        ON_THE_WAY = "on_the_way", "Yo‘lda"
        ARRIVED = "arrived", "Yetib keldi"
        COMPLETED = "completed", "Tugallandi"
        CANCELLED = "cancelled", "Bekor qilindi"

    customer = models.ForeignKey(
        "customers.Customer",
        on_delete=models.PROTECT,
        related_name="orders",

    )
    tariff = models.ForeignKey(
        "tariffs.Tariff",
        on_delete=models.PROTECT,
        related_name="orders",

    )

    driver = models.ForeignKey(
        "drivers.Driver",
        on_delete=models.PROTECT,
        related_name="orders",
        null=True,
        blank=True,
    )

    pickup_address = models.CharField(max_length=500, blank=True)
    pickup_latitude = models.FloatField(null=True, blank=True)
    pickup_longitude = models.FloatField(null=True, blank=True)
    destination_address = models.CharField(max_length=500)
    destination_latitude = models.FloatField(null=True, blank=True)
    destination_longitude = models.FloatField(null=True, blank=True)
    details = models.TextField(blank=True)
    starting_price = models.DecimalField(max_digits=10, decimal_places=2)
    price_per_km = models.DecimalField(max_digits=10, decimal_places=2)
    distance_km = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
    )
    total_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.WAITING,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"Buyurtma #{self.pk}"

