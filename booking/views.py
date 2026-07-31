import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.views.decorators.http import require_POST

from .forms import BookingForm
from .models import Booking
from .services import BookingService

# ============================================================
# BOOK SLOT PAGE
# ============================================================

@login_required(login_url="login")
def book_slot(request):

    if request.GET.get("payment") == "failed":
        messages.error(
            request,
            request.GET.get("reason") or "Payment failed. Please try again."
        )

    form = BookingForm()

    return render(
        request,
        "booking/book_slot.html",
        {
            "form": form
        }
    )


# ============================================================
# GET BOOKED SLOTS
# ============================================================

@login_required(login_url="login")
def get_slots(request):

    date = request.GET.get("date")

    booked_slots = BookingService.get_booked_slots(date)

    return JsonResponse({
        "booked_slots": booked_slots
    })


# ============================================================
# BOOKING HISTORY
# ============================================================

@login_required(login_url="login")
def my_bookings(request):

    bookings = Booking.objects.filter(user=request.user).order_by("-created_at")

    return render(
        request,
        "booking/my_bookings.html",
        {
            "bookings": bookings
        }
    )


# ============================================================
# CHECK BOOKING
# ============================================================

@login_required(login_url="login")
@require_POST
def check_booking(request):

    data = json.loads(request.body)

    result = BookingService.check_booking(data)

    return JsonResponse(result)


# ============================================================
# MONTHLY PLAN
# ============================================================

@login_required(login_url="login")
@require_POST
def monthly_dates(request):

    data = json.loads(request.body)

    year = int(data["year"])

    month = int(data["month"])

    weekdays = [int(w) for w in data.get("weekdays", [])]

    dates = BookingService.monthly_dates(
        year,
        month,
        weekdays
    )

    return JsonResponse({
        "dates": dates
    })


# ============================================================
# STORE BOOKING IN SESSION
# ============================================================

@login_required(login_url="login")
@require_POST
def prepare_booking(request):

    data = json.loads(request.body)

    request.session["booking"] = data

    return JsonResponse({
        "success": True
    })


# ============================================================
# CONFIRM BOOKING PAGE
# ============================================================

@login_required(login_url="login")
def confirm_booking(request):

    booking = request.session.get("booking")

    if booking is None:
        return redirect("book_slot")

    return render(
        request,
        "booking/confirm_booking.html",
        {
            "booking": booking
        }
    )

@login_required(login_url="login")
def calendar_events(request):

    year = int(request.GET.get("year"))

    month = int(request.GET.get("month"))

    events = BookingService.get_calendar_events(
        request.user,
        year,
        month
    )
    return JsonResponse(events, safe=False)


# ============================================================
# SAVE BOOKING
# ============================================================

@login_required(login_url="login")
@require_POST
def save_booking(request):

    booking = request.session.get("booking")

    if booking is None:

        messages.error(
            request,
            "Booking session expired."
        )

        return redirect("book_slot")

    BookingService.save_booking(
        request.user,
        booking
    )

    del request.session["booking"]

    messages.success(
        request,
        "Booking Successful!"
    )

    return redirect("booking_list")
