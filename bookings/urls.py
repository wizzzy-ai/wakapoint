from django.urls import path
from . import views

app_name = 'bookings'

urlpatterns = [
    path('search/', views.search_trips, name='search_trips'),
    path('book/<int:schedule_id>/', views.book_schedule, name='book_schedule'),
    path('history/', views.booking_history, name='booking_history'),
    path('my-ticket/<str:booking_ref>/', views.ticket_detail, name='my_ticket'),
    path('ticket/<str:booking_ref>/', views.ticket_detail, name='ticket_detail'),
    path('cancel/<str:booking_ref>/', views.cancel_booking, name='cancel_booking'),
    path('reschedule/<str:booking_ref>/', views.reschedule_booking_page, name='reschedule_booking'),
]
