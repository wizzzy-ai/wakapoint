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
app_name = 'dashboard'

urlpatterns = [
    path('', views.home, name='home'),
    path('dashboard/', views.overview, name='overview'),
    path('dashboard/admin/', views.admin_overview, name='admin_overview'),
    path('dashboard/admin/reports/', views.admin_booking_report, name='admin_booking_report'),
]
