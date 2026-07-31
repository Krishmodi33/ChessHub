import datetime
from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator


class Booking(models.Model):

    STATUS_CHOICES = [
        ("Pending", "Pending"),
        ("Booked", "Booked"),
        ("Cancelled", "Cancelled"),
    ]

    PLAN_CHOICES = [
        ("Basic", "Basic"),
        ("Premium", "Premium"),
        ("Custom", "Custom"),
    ]

    TABLE_CHOICES = [
        (1, "Table 1"),
        (2, "Table 2"),
        (3, "Table 3"),
        (4, "Table 4"),
    ]

    TIME_CHOICES = [
        ("09:00 AM", "09:00 AM"),
        ("10:00 AM", "10:00 AM"),
        ("11:00 AM", "11:00 AM"),
        ("12:00 PM", "12:00 PM"),
        ("01:00 PM", "01:00 PM"),
        ("02:00 PM", "02:00 PM"),
        ("03:00 PM", "03:00 PM"),
        ("04:00 PM", "04:00 PM"),
        ("05:00 PM", "05:00 PM"),
    ]

    CURRENT_YEAR, CURRENT_MONTH = datetime.date.today().year, datetime.date.today().month


    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="bookings"
    )

    booking_date = models.DateField()

    booking_time = models.CharField(
        max_length=10,
        choices=TIME_CHOICES
    )

    table_number = models.IntegerField(
        choices=TABLE_CHOICES
    )

    plan = models.CharField(
        max_length=20,
        choices=PLAN_CHOICES,
        default="Basic"
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="Pending"
    )

    year = models.IntegerField(
        validators=[MinValueValidator(CURRENT_YEAR)],
        default=CURRENT_YEAR
    )

    month = models.IntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(12)],
        default=CURRENT_MONTH
    )

    created_at = models.DateTimeField(auto_now_add=True)

    total_price = models.DecimalField(
    max_digits=8,
    decimal_places=2,
    default=0
)

    class Meta:
        ordering = ["-created_at"]
        unique_together = ("booking_date", "booking_time", "table_number")

    def save(self, *args, **kwargs):
        # Only fall back to the flat per-plan price when the caller
        # hasn't already computed one (e.g. a Premium booking's ₹2400
        # split across its 8 slots) — otherwise this clobbers it.
        if not self.total_price:
            prices = {
                "Basic": 300,
                "Premium": 2400,
                "Custom": 300,
            }

            self.total_price = prices.get(self.plan, 0)

        if isinstance(self.booking_date, str):
            self.booking_date = datetime.datetime.strptime(
                self.booking_date,
                "%Y-%m-%d"
            ).date()

        self.year = self.booking_date.year
        self.month = self.booking_date.month

        super().save(*args, **kwargs)


    def __str__(self):
        return f"{self.user.username} | Table {self.table_number} | {self.booking_date} | {self.booking_time}"