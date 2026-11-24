from django.urls import path

from . import views


app_name = "dashboard"

urlpatterns = [
    path("", views.dashboard_home, name="home"),
    path("bookings/", views.booking_list, name="bookings"),
    path(
        "bookings/<int:booking_id>/payment/",
        views.toggle_payment_status,
        name="toggle_payment",
    ),
    path("report/", views.booking_report, name="report"),
]
