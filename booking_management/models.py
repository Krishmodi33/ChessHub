from django.db import models
from django.contrib.auth.models import User


class Booking(models.Model):

    STATUS_CHOICES = [
        ("Booked", "Booked"),
        ("Pending", "Pending"),
        ("Cancelled", "Cancelled"),
    ]

    PLAN_CHOICES = [
        ("Hourly", "Hourly"),
        ("Daily", "Daily"),
        ("Monthly", "Monthly"),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE
    )

    booking_date = models.DateField()

    booking_time = models.TimeField()

    table_number = models.PositiveIntegerField()

    plan = models.CharField(
        max_length=20,
        choices=PLAN_CHOICES
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="Booked"
    )

    total_price = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=0
    )

    year = models.IntegerField()

    month = models.IntegerField()

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"{self.user.username} - {self.booking_date}"