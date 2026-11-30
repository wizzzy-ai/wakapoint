from django import forms
from django.forms import formset_factory
from django.utils import timezone

from transport.models import Route


class TripSearchForm(forms.Form):
    origin = forms.ChoiceField(
        choices=(('', 'Select an origin'),),
        widget=forms.Select(attrs={'aria-label': 'Departure city'}),
    )
    destination = forms.ChoiceField(
        choices=(('', 'Select a destination'),),
        widget=forms.Select(attrs={'aria-label': 'Destination city'}),
    )
    travel_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
    )
    passengers = forms.IntegerField(
        required=False,
        min_value=1,
        max_value=6,
        initial=1,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'min': 1,
            'max': 6,
        }),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        active_routes = Route.objects.filter(is_active=True)
        origins = sorted(
            set(active_routes.values_list('origin', flat=True)),
            key=str.casefold,
        )
        destinations = sorted(
            set(active_routes.values_list('destination', flat=True)),
            key=str.casefold,
        )
        self.fields['origin'].choices = (
            ('', 'Select an origin'),
        ) + tuple((city, city) for city in origins)
        self.fields['destination'].choices = (
            ('', 'Select a destination'),
        ) + tuple((city, city) for city in destinations)

    def clean(self):
        cleaned_data = super().clean()
        origin = cleaned_data.get('origin')
        destination = cleaned_data.get('destination')
        if origin and destination and not Route.objects.filter(
            origin__iexact=origin,
            destination__iexact=destination,
            is_active=True,
        ).exists():
            self.add_error(
                'destination',
                'No active route is available for this origin and destination.',
            )
        return cleaned_data

    def clean_travel_date(self):
        travel_date = self.cleaned_data['travel_date']
        if travel_date and travel_date < timezone.localdate():
            raise forms.ValidationError('Travel date cannot be in the past.')
        return travel_date


class BookingCreateForm(forms.Form):
    seats_booked = forms.IntegerField(min_value=1, max_value=6, widget=forms.HiddenInput())
    seat_numbers = forms.CharField(widget=forms.HiddenInput())


class PassengerDetailForm(forms.Form):
    full_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control', 'autocomplete': 'name'}),
    )
    phone = forms.CharField(
        max_length=20,
        widget=forms.TelInput(attrs={'class': 'form-control', 'autocomplete': 'tel'}),
    )
    email = forms.EmailField(
        required=False,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'autocomplete': 'email'}),
    )


def passenger_detail_formset_factory(passenger_count):
    return formset_factory(
        PassengerDetailForm,
        extra=0,
        min_num=passenger_count,
        max_num=passenger_count,
        validate_min=True,
        validate_max=True,
    )
