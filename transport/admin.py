from datetime import datetime

from django.contrib import admin
from django.db.models import Exists, OuterRef
from django.utils import timezone
from django.contrib import messages

from accounts.admin_permissions import AdminRoleRequiredMixin
from bookings.models import Booking
from bookings.services import cancel_schedule_for_company
from .forms import BusForm, RouteForm, ScheduleForm
from .models import Bus, Route, Schedule


@admin.register(Route)
class RouteAdmin(AdminRoleRequiredMixin, admin.ModelAdmin):
    form = RouteForm
    list_display = ('origin', 'destination', 'duration_estimate', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('origin', 'destination')


@admin.register(Bus)
class BusAdmin(AdminRoleRequiredMixin, admin.ModelAdmin):
    form = BusForm
    list_display = ('name_or_plate', 'bus_type', 'total_seats', 'is_active')
    list_filter = ('bus_type', 'is_active')
    search_fields = ('name_or_plate',)


@admin.register(Schedule)
class ScheduleAdmin(AdminRoleRequiredMixin, admin.ModelAdmin):
    form = ScheduleForm
    list_display = ('route', 'bus', 'departure_date', 'departure_time', 'fare', 'status')
    fields = ('route', 'bus', 'departure_date', 'departure_time', 'fare')
    list_filter = ('status', 'departure_date', 'route')
    search_fields = ('route__origin', 'route__destination', 'bus__name_or_plate')
    date_hierarchy = 'departure_date'
    autocomplete_fields = ('route', 'bus')
    list_select_related = ('route', 'bus')
    actions = ('cancel_boarding',)

    def get_actions(self, request):
        actions = super().get_actions(request)
        actions.pop('delete_selected', None)
        return actions

    @admin.action(description='Cancel selected departures and record full refunds')
    def cancel_boarding(self, request, queryset):
        schedules = list(queryset)
        affected_bookings = sum(
            cancel_schedule_for_company(schedule.pk) for schedule in schedules
        )
        self.message_user(
            request,
            f'Cancelled {len(schedules)} departure(s) and recorded full refunds for '
            f'{affected_bookings} confirmed booking(s).',
            messages.SUCCESS,
        )

    def get_queryset(self, request):
        confirmed_bookings = Booking.objects.filter(
            schedule_id=OuterRef('pk'),
            status='CONFIRMED',
        )
        return super().get_queryset(request).annotate(
            has_confirmed_bookings=Exists(confirmed_bookings)
        )

    def has_change_permission(self, request, obj=None):
        if obj and (
            self._has_departed(obj) or self._has_confirmed_bookings(obj)
        ):
            return False
        return super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        if obj and (
            self._has_departed(obj) or self._has_confirmed_bookings(obj)
        ):
            return False
        return super().has_delete_permission(request, obj)

    @staticmethod
    def _has_confirmed_bookings(schedule):
        if hasattr(schedule, 'has_confirmed_bookings'):
            return schedule.has_confirmed_bookings
        return schedule.bookings.filter(status='CONFIRMED').exists()

    @staticmethod
    def _has_departed(schedule):
        departure = timezone.make_aware(
            datetime.combine(schedule.departure_date, schedule.departure_time)
        )
        return departure <= timezone.now()
