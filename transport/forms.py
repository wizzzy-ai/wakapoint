from datetime import datetime

from django import forms
from django.db.models import Q, Sum
from django.utils import timezone

from .models import Bus, Route, Schedule


class StyledModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            css_class = 'form-check-input' if isinstance(
                field.widget, forms.CheckboxInput
            ) else 'form-control'
            field.widget.attrs['class'] = (
                f"{field.widget.attrs.get('class', '')} {css_class}".strip()
            )


class RouteForm(StyledModelForm):
    class Meta:
        model = Route
        fields = ('origin', 'destination', 'duration_estimate', 'description', 'is_active')
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }

    def clean(self):
        cleaned_data = super().clean()
        origin = cleaned_data.get('origin', '').strip()
        destination = cleaned_data.get('destination', '').strip()
        cleaned_data['origin'] = origin
        cleaned_data['destination'] = destination

        if origin and destination:
            if origin.casefold() == destination.casefold():
                self.add_error('destination', 'Origin and destination must differ.')
            duplicate_routes = Route.objects.filter(
                origin__iexact=origin,
                destination__iexact=destination,
            )
            if self.instance.pk:
                duplicate_routes = duplicate_routes.exclude(pk=self.instance.pk)
            if duplicate_routes.exists():
                self.add_error(
                    'destination',
                    'A route with this origin and destination already exists.',
                )
        return cleaned_data


class BusForm(StyledModelForm):
    class Meta:
        model = Bus
        fields = ('name_or_plate', 'bus_type', 'total_seats', 'is_active')

    def clean_total_seats(self):
        total_seats = self.cleaned_data['total_seats']
        if total_seats < 1:
            raise forms.ValidationError('A bus must have at least one seat.')
        return total_seats

    def clean(self):
        cleaned_data = super().clean()
        name_or_plate = cleaned_data.get('name_or_plate', '').strip()
        cleaned_data['name_or_plate'] = name_or_plate
        if name_or_plate:
            duplicate_buses = Bus.objects.filter(
                name_or_plate__iexact=name_or_plate,
            )
            if self.instance.pk:
                duplicate_buses = duplicate_buses.exclude(pk=self.instance.pk)
            if duplicate_buses.exists():
                self.add_error(
                    'name_or_plate',
                    'A bus with this name or plate is already registered.',
                )

        total_seats = cleaned_data.get('total_seats')
        if self.instance.pk and total_seats:
            over_capacity = self.instance.schedules.annotate(
                confirmed_seats=Sum(
                    'bookings__seats_booked',
                    filter=Q(bookings__status='CONFIRMED'),
                )
            ).filter(confirmed_seats__gt=total_seats).exists()
            if over_capacity:
                self.add_error(
                    'total_seats',
                    'Capacity cannot be lower than seats already booked on a schedule.',
                )
        return cleaned_data


class ScheduleForm(StyledModelForm):
    class Meta:
        model = Schedule
        fields = ('route', 'bus', 'departure_date', 'departure_time', 'fare')
        widgets = {
            'departure_date': forms.DateInput(attrs={'type': 'date'}),
            'departure_time': forms.TimeInput(attrs={'type': 'time'}),
            'fare': forms.NumberInput(attrs={'min': '0.01', 'step': '0.01'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        route = cleaned_data.get('route')
        bus = cleaned_data.get('bus')
        fare = cleaned_data.get('fare')
        departure_date = cleaned_data.get('departure_date')
        departure_time = cleaned_data.get('departure_time')
        if route and not route.is_active:
            self.add_error('route', 'Choose an active route for a new schedule.')
        if bus and not bus.is_active:
            self.add_error('bus', 'Choose an active bus for a new schedule.')
        if fare is not None and fare <= 0:
            self.add_error('fare', 'The fare must be greater than zero.')
        if departure_date and departure_time:
            departure = timezone.make_aware(
                datetime.combine(departure_date, departure_time)
            )
            if departure <= timezone.now():
                self.add_error(
                    'departure_date',
                    'A schedule must depart in the future.',
                )
        return cleaned_data


class ScheduleFilterForm(forms.Form):
    departure_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
    )
    route = forms.ModelChoiceField(
        queryset=Route.objects.order_by('origin', 'destination'),
        required=False,
        empty_label='All routes',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    status = forms.ChoiceField(
        required=False,
        choices=(('', 'All statuses'),) + Schedule.STATUS_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
