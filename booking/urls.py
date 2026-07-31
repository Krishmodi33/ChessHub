from django.urls import path

from . import views

urlpatterns = [
    path("", views.book_slot, name="book_slot"),
    path("book/", views.book_slot),
    path("slots/", views.get_slots, name="get_slots"),
    path("check/", views.check_booking, name="check_booking"),
    path("monthly/", views.monthly_dates, name="monthly_dates"),
    path("prepare/", views.prepare_booking, name="prepare_booking"),
    path("confirm/", views.confirm_booking, name="confirm_booking"),
    path("save/", views.save_booking, name="save_booking"),
    path("history/", views.my_bookings, name="my_bookings"),
    path("calendar/", views.calendar_events,name="calendar_events"),
]