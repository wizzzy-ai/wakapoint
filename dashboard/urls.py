from django.urls import path

from . import views


app_name = 'dashboard'

urlpatterns = [
    path('', views.home, name='home'),
    path('dashboard/', views.overview, name='overview'),
    path('dashboard/admin/', views.admin_overview, name='admin_overview'),
    path('dashboard/notifications/', views.notifications, name='notifications'),
    path(
        'dashboard/notifications/<int:notification_id>/read/',
        views.mark_notification_read,
        name='mark_notification_read',
    ),
    path('dashboard/admin/scanner/', views.barcode_scanner, name='barcode_scanner'),
    path('dashboard/admin/scanner/lookup/', views.ticket_lookup, name='ticket_lookup'),
    path(
        'dashboard/admin/reports/',
        views.admin_booking_report,
        name='admin_booking_report',
    ),
]
