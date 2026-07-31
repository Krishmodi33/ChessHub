from django import forms
from .models import Booking


class BookingForm(forms.ModelForm):

    class Meta:
        model = Booking

        fields = [
            "booking_date",
            "booking_time",
            "table_number",
            "plan",
        ]

        widgets = {

            "booking_date": forms.DateInput(
                attrs={
                    "type": "date",
                    "class": "form-control",
                }
            ),

            "booking_time": forms.Select(
                attrs={
                    "class": "form-control",
                }
            ),

            "table_number": forms.Select(
                attrs={
                    "class": "form-control",
                }
            ),

            "plan": forms.Select(
                attrs={
                    "class": "form-control",
                }
            ),

        }