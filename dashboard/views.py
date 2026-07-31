from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from booking.models import Booking
from .models import Tournament
import json


@login_required(login_url="login")
def dashboard(request):

    bookings = Booking.objects.filter(
    user=request.user
)

    active_bookings = bookings.filter(status="Booked")

    booked_dates = list(
        active_bookings.values_list("booking_date", flat=True).distinct()
    )

    booked_dates = [
        date.strftime("%Y-%m-%d")
        for date in booked_dates
    ]

    context = {
        "profile": getattr(request.user, "profile", None),
        "total_slots": bookings.count(),
        "active_slots": active_bookings.count(),
        "cancelled": bookings.filter(status="Cancelled").count(),
        "holiday": 0,
        "tournaments": Tournament.objects.all()[:5],
        "booked_dates": json.dumps(booked_dates),
    }

    return render(request, "dashboard/dashboard.html", context)