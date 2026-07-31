from django.contrib import admin
from .models import Booking


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "booking_date",
        "booking_time",
        "table_number",
        "plan",
        "status",
    )

    list_filter = (
        "status",
        "plan",
        "booking_date",

    )

    search_fields = (
        "user__username",
    )