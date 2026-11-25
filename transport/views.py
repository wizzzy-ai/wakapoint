from datetime import datetime
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q, Sum, Value
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.admin_permissions import admin_required
from bookings.models import Booking
from .forms import BusForm, RouteForm, ScheduleFilterForm, ScheduleForm
from .models import Bus, Route, Schedule


def _render_admin(request, template_name, context):
    return render(request, template_name, {
        **context,
        'is_dashboard': True,
        'body_route': 'admin',
    })


def _page(queryset, request):
    return Paginator(queryset, 25).get_page(request.GET.get('page'))


def _departure_datetime(schedule):
    return timezone.make_aware(
        datetime.combine(schedule.departure_date, schedule.departure_time)
    )


@admin_required
def management_home(request):
    now = timezone.localtime()
    upcoming = Schedule.objects.filter(
        status='SCHEDULED',
        route__is_active=True,
        bus__is_active=True,
    ).filter(
        Q(departure_date__gt=now.date())
        | Q(departure_date=now.date(), departure_time__gte=now.time())
    ).annotate(
        confirmed_seats_booked=Coalesce(
            Sum('bookings__seats_booked', filter=Q(bookings__status='CONFIRMED')),
            Value(0),
        )
    ).select_related('route', 'bus').order_by('departure_date', 'departure_time')[:8]
    return _render_admin(request, 'transport/admin/management_home.html', {
        'route_count': Route.objects.count(),
        'active_route_count': Route.objects.filter(is_active=True).count(),
        'bus_count': Bus.objects.count(),
        'active_bus_count': Bus.objects.filter(is_active=True).count(),
        'schedule_count': Schedule.objects.count(),
        'upcoming_schedules': upcoming,
    })


@admin_required
def route_list(request):
    routes = Route.objects.all()
    search = request.GET.get('q', '').strip()
    status = request.GET.get('status', '')
    if search:
        routes = routes.filter(
            Q(origin__icontains=search)
            | Q(destination__icontains=search)
            | Q(duration_estimate__icontains=search)
        )
    if status == 'active':
        routes = routes.filter(is_active=True)
    elif status == 'inactive':
        routes = routes.filter(is_active=False)
    page_obj = _page(routes, request)
    return _render_admin(request, 'transport/admin/route_list.html', {
        'page_obj': page_obj,
        'routes': page_obj.object_list,
        'search': search,
        'status': status,
    })


@admin_required
def route_create(request):
    form = RouteForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        route = form.save()
        messages.success(request, f'Route {route} was created.')
        return redirect('transport:route_list')
    return _render_admin(request, 'transport/admin/form.html', {
        'form': form,
        'title': 'Add route',
        'cancel_url': 'transport:route_list',
    })


@admin_required
def route_update(request, pk):
    route = get_object_or_404(Route, pk=pk)
    form = RouteForm(request.POST or None, instance=route)
    if request.method == 'POST' and form.is_valid():
        route = form.save()
        messages.success(request, f'Route {route} was updated.')
        return redirect('transport:route_list')
    return _render_admin(request, 'transport/admin/form.html', {
        'form': form,
        'title': f'Edit route: {route}',
        'cancel_url': 'transport:route_list',
    })


@admin_required
@require_POST
def route_toggle_active(request, pk):
    route = get_object_or_404(Route, pk=pk)
    route.is_active = not route.is_active
    route.save(update_fields=['is_active'])
    state = 'activated' if route.is_active else 'deactivated'
    messages.success(request, f'Route {route} was {state}.')
    return redirect('transport:route_list')


@admin_required
def bus_list(request):
    buses = Bus.objects.order_by('name_or_plate')
    search = request.GET.get('q', '').strip()
    status = request.GET.get('status', '')
    if search:
        buses = buses.filter(
            Q(name_or_plate__icontains=search) | Q(bus_type__icontains=search)
        )
    if status == 'active':
        buses = buses.filter(is_active=True)
    elif status == 'inactive':
        buses = buses.filter(is_active=False)
    page_obj = _page(buses, request)
    return _render_admin(request, 'transport/admin/bus_list.html', {
        'page_obj': page_obj,
        'buses': page_obj.object_list,
        'search': search,
        'status': status,
    })


@admin_required
def bus_create(request):
    form = BusForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        bus = form.save()
        messages.success(request, f'Bus {bus.name_or_plate} was registered.')
        return redirect('transport:bus_list')
    return _render_admin(request, 'transport/admin/form.html', {
        'form': form,
        'title': 'Register bus',
        'cancel_url': 'transport:bus_list',
    })


@admin_required
def bus_update(request, pk):
    bus = get_object_or_404(Bus, pk=pk)
    form = BusForm(request.POST or None, instance=bus)
    if request.method == 'POST' and form.is_valid():
        bus = form.save()
        messages.success(request, f'Bus {bus.name_or_plate} was updated.')
        return redirect('transport:bus_list')
    return _render_admin(request, 'transport/admin/form.html', {
        'form': form,
        'title': f'Edit bus: {bus.name_or_plate}',
        'cancel_url': 'transport:bus_list',
    })


@admin_required
@require_POST
def bus_toggle_active(request, pk):
    bus = get_object_or_404(Bus, pk=pk)
    bus.is_active = not bus.is_active
    bus.save(update_fields=['is_active'])
    state = 'activated' if bus.is_active else 'deactivated'
    messages.success(request, f'Bus {bus.name_or_plate} was {state}.')
    return redirect('transport:bus_list')


@admin_required
def schedule_list(request):
    form = ScheduleFilterForm(request.GET or None)
    schedules = Schedule.objects.select_related('route', 'bus').annotate(
        confirmed_seats_booked=Coalesce(
            Sum('bookings__seats_booked', filter=Q(bookings__status='CONFIRMED')),
            Value(0),
        )
    ).order_by('-departure_date', '-departure_time', '-pk')
    if form.is_valid():
        if form.cleaned_data.get('departure_date'):
            schedules = schedules.filter(
                departure_date=form.cleaned_data['departure_date']
            )
        if form.cleaned_data.get('route'):
            schedules = schedules.filter(route=form.cleaned_data['route'])
        if form.cleaned_data.get('status'):
            schedules = schedules.filter(status=form.cleaned_data['status'])
    elif request.GET:
        schedules = schedules.none()
    page_obj = _page(schedules, request)
    now = timezone.now()
    for schedule in page_obj.object_list:
        departure = _departure_datetime(schedule)
        schedule.can_edit = (
            schedule.status == 'SCHEDULED' and departure > now
        )
        schedule.can_complete = (
            schedule.status == 'SCHEDULED' and departure <= now
        )
    return _render_admin(request, 'transport/admin/schedule_list.html', {
        'form': form,
        'page_obj': page_obj,
        'schedules': page_obj.object_list,
    })


@admin_required
def schedule_create(request):
    form = ScheduleForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        schedule = form.save()
        messages.success(request, 'Schedule was created.')
        return redirect('transport:schedule_list')
    return _render_admin(request, 'transport/admin/form.html', {
        'form': form,
        'title': 'Create schedule',
        'cancel_url': 'transport:schedule_list',
    })


@admin_required
def schedule_update(request, pk):
    schedule = get_object_or_404(
        Schedule.objects.select_related('route', 'bus'),
        pk=pk,
    )
    if schedule.status != 'SCHEDULED' or _departure_datetime(schedule) <= timezone.now():
        messages.error(request, 'Only scheduled trips before departure can be edited.')
        return redirect('transport:schedule_list')
    if schedule.bookings.filter(status='CONFIRMED').exists():
        messages.error(
            request,
            'This schedule has confirmed bookings. Cancel it or manage the bookings instead of changing its details.',
        )
        return redirect('transport:schedule_list')
    form = ScheduleForm(request.POST or None, instance=schedule)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Schedule was updated.')
        return redirect('transport:schedule_list')
    return _render_admin(request, 'transport/admin/form.html', {
        'form': form,
        'title': 'Edit schedule',
        'cancel_url': 'transport:schedule_list',
    })


@admin_required
@require_POST
def schedule_cancel(request, pk):
    with transaction.atomic():
        schedule = get_object_or_404(
            Schedule.objects.select_for_update().select_related('route', 'bus'),
            pk=pk,
        )
        if schedule.status != 'SCHEDULED':
            messages.error(request, 'Only scheduled trips can be cancelled.')
            return redirect('transport:schedule_list')
        if _departure_datetime(schedule) <= timezone.now():
            messages.error(request, 'A trip cannot be cancelled after departure.')
            return redirect('transport:schedule_list')
        cancelled_count = Booking.objects.select_for_update().filter(
            schedule=schedule,
            status='CONFIRMED',
        ).update(status='CANCELLED')
        schedule.status = 'CANCELLED'
        schedule.save(update_fields=['status'])
    messages.success(
        request,
        f'Schedule cancelled. {cancelled_count} confirmed booking(s) were cancelled.',
    )
    return redirect('transport:schedule_list')


@admin_required
@require_POST
def schedule_complete(request, pk):
    with transaction.atomic():
        schedule = get_object_or_404(
            Schedule.objects.select_for_update().select_related('route', 'bus'),
            pk=pk,
        )
        if schedule.status != 'SCHEDULED':
            messages.error(request, 'Only scheduled trips can be marked completed.')
            return redirect('transport:schedule_list')
        if _departure_datetime(schedule) > timezone.now():
            messages.error(request, 'A trip cannot be completed before departure.')
            return redirect('transport:schedule_list')
        Booking.objects.select_for_update().filter(
            schedule=schedule,
            status='CONFIRMED',
        ).update(status='COMPLETED')
        schedule.status = 'COMPLETED'
        schedule.save(update_fields=['status'])
    messages.success(request, 'Schedule and its confirmed bookings were completed.')
    return redirect('transport:schedule_list')
