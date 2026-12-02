from django.db import models

class Driver(models.Model):
    telegram_id = models.BigIntegerField(unique=True)
    full_name = models.CharField(max_length=255)
    phone_number = models.CharField(max_length=32)
    car_model = models.CharField(max_length=100)
    car_number = models.CharField(max_length=20)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.full_name} — {self.car_number}"
