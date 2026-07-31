from googleapiclient.discovery import build
from datetime import datetime, timezone,date as date_type
from calendar import Calendar
from django.conf import settings
from .models import Booking

class BookingService:

    BASIC_PRICE = 300
    MONTHLY_PRICE = 2400
    CUSTOM_PRICE = 300

    # NOTE: this must exactly match Google's public holiday calendar ID.
    # "en.indian.official#holiday@..." does NOT exist and causes every
    # request to 404 (silently swallowed below), which is why holidays
    # were disappearing entirely.
    HOLIDAY_CALENDAR_ID = "en.indian#holiday@group.v.calendar.google.com"

    # ==========================================================
    # PRICE
    # ==========================================================

    @staticmethod
    def calculate_price(plan, total_slots):

        plan = plan.lower()

        if plan == "basic":
            return BookingService.BASIC_PRICE

        if plan == "monthly":
            return BookingService.MONTHLY_PRICE

        if plan == "custom":
            return total_slots * BookingService.CUSTOM_PRICE

        return 0

    # ==========================================================
    # MONTHLY DATES
    # ==========================================================

    @staticmethod
    def monthly_dates(year, month, weekdays):

        dates = []

        cal = Calendar()

        for day in cal.itermonthdates(year, month):

            if day.month != month:
                continue

            if day.weekday() in weekdays:
                dates.append(day.strftime("%Y-%m-%d"))

            if len(dates) == 8:
                break

        return dates

    # ==========================================================
    # VALIDATIONS
    # ==========================================================

    @staticmethod
    def validate_basic(dates):

        return len(dates) == 1

    @staticmethod
    def validate_custom(dates):

        return len(dates) >= 1

    @staticmethod
    def validate_monthly(weekdays, dates):

        for date in dates:

            current = datetime.strptime(
                date,
                "%Y-%m-%d"
            )

            if current.weekday() not in weekdays:
                return False

        return True

    # ==========================================================
    # SLOT AVAILABLE
    # ==========================================================

    @staticmethod
    def slot_available(date, time, table):

        return not Booking.objects.filter(

            booking_date=date,

            booking_time=time,

            table_number=table,

            status="Booked"

        ).exists()

    # ==========================================================
    # GOOGLE HOLIDAYS
    # ==========================================================

    @staticmethod
    def get_holidays(year, month):

        try:

            service = build(
                "calendar",
                "v3",
                developerKey=settings.GOOGLE_API_KEY
            )

            # First day of month
            start = datetime(
                year,
                month,
                1,
                tzinfo=timezone.utc
            )

            # First day of next month
            if month == 12:
                end = datetime(
                    year + 1,
                    1,
                    1,
                    tzinfo=timezone.utc
                )
            else:
                end = datetime(
                    year,
                    month + 1,
                    1,
                    tzinfo=timezone.utc
                )

            result = service.events().list(
                calendarId=BookingService.HOLIDAY_CALENDAR_ID,
                timeMin=start.isoformat(),
                timeMax=end.isoformat(),
                singleEvents=True,
                orderBy="startTime"
            ).execute()

            holidays = []

            for event in result.get("items", []):

                holidays.append({

                    "title": event["summary"],

                    "date": event["start"]["date"]

                })

            return holidays

        except Exception as e:

            print("Google Calendar Error:", e)

            return []

    # ==========================================================
    # GET BOOKED SLOTS
    # ==========================================================

    @staticmethod
    def get_booked_slots(date):

        bookings = Booking.objects.filter(
            booking_date=date,
            status="Booked"
        ).values_list(
            "booking_time",
            flat=True
        )

        return list(bookings)

    # ==========================================================
    # CHECK BOOKING
    # ==========================================================

    @staticmethod
    def check_booking(data):

        plan = data.get("plan", "").lower()

        dates = data.get("dates", [])

        table = int(
            str(data.get("table", "1")).replace("Table ", "")
        )

        time = data.get("time")

        weekdays = [int(w) for w in data.get("weekdays", [])]

        booked = []

        # -----------------------------
        # VALIDATE PLAN
        # -----------------------------

        if plan == "basic":

            if not BookingService.validate_basic(dates):

                return {
                    "success": False,
                    "message": "Basic plan allows only one booking."
                }

        elif plan == "monthly":

            if len(weekdays) != 2:

                return {
                    "success": False,
                    "message": "Please select two weekdays."
                }

            if not BookingService.validate_monthly(
                weekdays,
                dates
            ):

                return {
                    "success": False,
                    "message": "Invalid monthly dates."
                }

        elif plan == "custom":

            if not BookingService.validate_custom(dates):

                return {
                    "success": False,
                    "message": "Select at least one date."
                }

        # -----------------------------
        # HOLIDAY CHECK
        # -----------------------------
        # Fetch holidays per the ACTUAL month/year of each date being
        # booked (not "today"), and cache per (year, month) so we hit
        # the Google API once per distinct month instead of once per
        # date.

        holiday_cache = {}

        for date in dates:

            current = datetime.strptime(date, "%Y-%m-%d")

            key = (current.year, current.month)

            if key not in holiday_cache:
                holiday_cache[key] = {
                    h["date"] for h in BookingService.get_holidays(*key)
                }

            if date in holiday_cache[key]:

                return {
                    "success": False,
                    "message": f"{date} is a holiday. Booking is not allowed."
                }

        # -----------------------------
        # CHECK ALREADY BOOKED
        # -----------------------------

        for date in dates:

            if not BookingService.slot_available(
                date,
                time,
                table
            ):

                booked.append(date)

        total = BookingService.calculate_price(
            plan,
            len(dates)
        )

        return {

            "success": len(booked) == 0,

            "message": "" if len(booked) == 0 else "Some dates are already booked.",

            "booked": booked,

            "slots": len(dates),

            "total": total

        }

    # ==========================================================
    # SAVE BOOKING
    # ==========================================================

    @staticmethod
    def save_booking(user, booking):

        dates = booking["dates"]

        plan = "Premium" if booking["plan"] == "monthly" else booking["plan"].title()

        # booking["total"] is the price for the whole booking (e.g. the
        # full ₹2400 monthly plan), so split it evenly across each slot
        # rather than billing the full amount on every row.
        price_per_slot = booking["total"] / len(dates) if dates else 0

        for date in dates:

            Booking.objects.create(

                user=user,

                booking_date=date,

                booking_time=booking["time"],

                table_number=int(
                    str(booking["table"]).replace("Table ", "")
                ),

                plan=plan,
                total_price=price_per_slot,
                status="Booked"

            )

    # ==========================================================
    # CALENDAR EVENTS
    # ==========================================================

    @staticmethod
    def get_calendar_events(user, year, month):

        holidays = BookingService.get_holidays(year, month)

        events = []

        # Google Holidays
        for holiday in holidays:

            events.append({

                "title": holiday["title"],

                "start": holiday["date"],

                "allDay": True,

                "classNames": ["holiday"],
            })

        # Booked Dates
        bookings = Booking.objects.filter(
            user=user,
            booking_date__year=year,
            booking_date__month=month,
            status="Booked"
        )

        for booking in bookings:

            events.append({

                "title": "Booked",

                "start": booking.booking_date.strftime("%Y-%m-%d"),

                "allDay": True,

                "classNames": ["booked"]

            })

        return events

    # ==========================================================
    # MONTHLY RESCHEDULE VALIDATION
    # ==========================================================

    @staticmethod
    def valid_monthly_reschedule(booking, new_date):

        # A Premium (monthly) slot must stay on the same weekday it was
        # originally booked for, since the plan is sold as "two fixed
        # weekdays per month".
        return new_date.weekday() == booking.booking_date.weekday()

    # ==========================================================
    # IS HOLIDAY (single-date convenience check)
    # ==========================================================

    @staticmethod
    def is_holiday(date_value):

        # Convert string to date if needed
        if isinstance(date_value, str):
            current = datetime.strptime(
                date_value,
                "%Y-%m-%d"
            ).date()
        elif isinstance(date_value, date_type):
            current = date_value
        else:
            return False

        holidays = BookingService.get_holidays(
            current.year,
            current.month
        )

        return any(
            h["date"] == current.strftime("%Y-%m-%d")
            for h in holidays
        )