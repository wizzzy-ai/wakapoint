from django.contrib import admin

from .models import Booking, PassengerDetail


class PassengerDetailInline(admin.TabularInline):
    model = PassengerDetail
    extra = 0


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = (
        'booking_ref', 'passenger', 'schedule', 'seats_booked',
        'total_amount', 'status', 'payment_status', 'booked_at',
    )
    list_filter = ('status', 'payment_status', 'booked_at')
    search_fields = (
        'booking_ref', 'passenger__full_name', 'passenger__email',
        'schedule__route__origin', 'schedule__route__destination',
    )
    readonly_fields = ('booking_ref', 'booked_at')
    date_hierarchy = 'booked_at'
    inlines = (PassengerDetailInline,)


@admin.register(PassengerDetail)
class PassengerDetailAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'booking', 'phone', 'email')
    search_fields = ('full_name', 'phone', 'email', 'booking__booking_ref')
