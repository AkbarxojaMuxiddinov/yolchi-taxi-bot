from django.db import models
from django.core.validators import MinValueValidator

class Tariff(models.Model):
    name = models.CharField(max_length=100)
    starting_price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    price_per_km = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name