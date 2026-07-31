from django.shortcuts import render
from django.shortcuts import redirect
from django.shortcuts import get_object_or_404

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Sum

from booking.models import Booking

from .forms import RescheduleBookingForm

@login_required(login_url="login")
def booking_list(request):

    if request.GET.get("payment") == "success":
        messages.success(request, "Payment successful! Your booking is confirmed.")

    bookings = Booking.objects.filter(
        user=request.user
    ).select_related(
        "user"
    ).order_by(
        "-created_at"
    )

    context = {

        "bookings": bookings,

        "booked_count": bookings.filter(
            status="Booked"
        ).count(),

        "pending_count": bookings.filter(
            status="Pending"
        ).count(),

        "cancelled_count": bookings.filter(
            status="Cancelled"
        ).count(),

        "revenue": bookings.aggregate(
            total=Sum("total_price")
        )["total"] or 0,

        "form": RescheduleBookingForm()

    }

    return render(
        request,
        "booking_management/booking_list.html",
        context
    )

from datetime import datetime
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, get_object_or_404

from booking.models import Booking
from booking.services import BookingService   # wherever your helper methods are


@login_required(login_url="login")
def reschedule_booking(request, id):

    booking = get_object_or_404(
        Booking,
        id=id,
        user=request.user
    )

    if request.method == "POST":

        form = RescheduleBookingForm(
            request.POST,
            instance=booking
        )

        if form.is_valid():

            new_date = form.cleaned_data["booking_date"]

            # Holiday validation
            if BookingService.is_holiday(new_date):

                messages.error(
                    request,
                    f"Booking cannot be rescheduled to {new_date.strftime('%d %B %Y')} because it is a public holiday."
                )

                return redirect("booking_list")

            # Check if the slot is already booked
            if Booking.objects.filter(
                booking_date=new_date,
                booking_time=booking.booking_time,
                table_number=booking.table_number,
                status="Booked"
            ).exclude(id=booking.id).exists():

                messages.error(
                    request,
                    "This table is already booked for the selected date and time."
                )

                return redirect("booking_list")

            # Monthly plan validation
            if booking.plan == "Premium":

                if not BookingService.valid_monthly_reschedule(
                    booking,
                    new_date
                ):

                    messages.error(
                        request,
                        "The selected date does not match your monthly booking schedule."
                    )

                    return redirect("booking_list")

            form.save()

            messages.success(
                request,
                "Booking rescheduled successfully."
            )

        else:

            messages.error(
                request,
                "Please select a valid date."
            )

    return redirect("booking_list")

@login_required(login_url="login")
def delete_booking(request, id):

    booking = get_object_or_404(
        Booking,
        id=id,
        user=request.user
    )

    if request.method == "POST":

        booking.delete()

        messages.success(
            request,
            "Booking deleted successfully."
        )

    return redirect("booking_list")