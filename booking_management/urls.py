from django.urls import path
from . import views

urlpatterns = [

    path(
        "",
        views.booking_list,
        name="booking_list"
    ),

    path(
        "reschedule/<int:id>/",
        views.reschedule_booking,
        name="reschedule_booking"
    ),

    path(
        "delete/<int:id>/",
        views.delete_booking,
        name="delete_booking"
    ),

]