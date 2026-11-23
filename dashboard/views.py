from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Sum
from django.shortcuts import render
from django.utils import timezone

from accounts.models import User
from bookings.models import Booking
from transport.models import Bus, Route, Schedule


@staff_member_required
def overview(request):
    today = timezone.localdate()
    bookings = Booking.objects.select_related(
        'passenger', 'schedule__route', 'schedule__bus'
    )
    upcoming_schedules = Schedule.objects.select_related('route', 'bus').filter(
        departure_date__gte=today, status='SCHEDULED', route__is_active=True,
        bus__is_active=True,
    ).order_by('departure_date', 'departure_time')

    return render(request, 'dashboard/overview.html', {
        'today': today,
        'counts': {
            'bookings': Booking.objects.count(),
            'confirmed': Booking.objects.filter(status='CONFIRMED').count(),
            'routes': Route.objects.filter(is_active=True).count(),
            'buses': Bus.objects.filter(is_active=True).count(),
            'passengers': User.objects.filter(role='PASSENGER').count(),
        },
        'paid_revenue': Booking.objects.filter(
            status='CONFIRMED', payment_status='PAID'
        ).aggregate(total=Sum('total_amount'))['total'],
        'recent_bookings': bookings.order_by('-booked_at')[:8],
        'upcoming_schedules': upcoming_schedules[:8],
    })
