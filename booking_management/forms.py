from django import forms
from booking.models import Booking


class RescheduleBookingForm(forms.ModelForm):

    class Meta:

        model = Booking

        fields = ["booking_date"]

        widgets = {
            "booking_date": forms.DateInput(
                attrs={
                    "type": "date",
                    "class": "form-control"
                }
            )
        }