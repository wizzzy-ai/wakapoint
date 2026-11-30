from django.contrib import admin

from accounts.admin_permissions import AdminRoleRequiredMixin
from .models import Booking, PassengerDetail


class PassengerDetailInline(admin.TabularInline):
    model = PassengerDetail
    extra = 0


@admin.register(Booking)
class BookingAdmin(AdminRoleRequiredMixin, admin.ModelAdmin):
    list_display = (
        'booking_ref', 'passenger', 'schedule', 'seats_booked',
        'total_amount', 'refund_amount', 'status', 'payment_status', 'booked_at',
    )
    list_filter = ('status', 'payment_status', 'booked_at', 'schedule__route', 'passenger')
    list_editable = ('payment_status',)
    list_select_related = ('passenger', 'schedule__route', 'schedule__bus')
    search_fields = (
        'booking_ref', 'passenger__full_name', 'passenger__email',
        'schedule__route__origin', 'schedule__route__destination',
    )
    readonly_fields = ('booking_ref', 'booked_at', 'refund_amount')
    date_hierarchy = 'booked_at'
    inlines = (PassengerDetailInline,)


@admin.register(PassengerDetail)
class PassengerDetailAdmin(AdminRoleRequiredMixin, admin.ModelAdmin):
    list_display = ('full_name', 'booking', 'seat_number', 'phone', 'email')
    search_fields = ('full_name', 'phone', 'email', 'booking__booking_ref')
    list_select_related = ('booking',)
