from django.urls import path

from . import views


app_name = 'dashboard'

urlpatterns = [
    path('', views.home, name='home'),
    path('dashboard/', views.overview, name='overview'),
    path('dashboard/admin/', views.admin_overview, name='admin_overview'),
    path(
        'dashboard/admin/reports/',
        views.admin_booking_report,
        name='admin_booking_report',
    ),
]
