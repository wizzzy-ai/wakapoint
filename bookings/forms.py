from django import forms
from django.forms import formset_factory
from django.utils import timezone

from transport.models import Route


NIGERIAN_STATES = (
    ('Umuahia', 'Abia — Umuahia'),
    ('Yola', 'Adamawa — Yola'),
    ('Uyo', 'Akwa Ibom — Uyo'),
    ('Awka', 'Anambra — Awka'),
    ('Bauchi', 'Bauchi — Bauchi'),
    ('Yenagoa', 'Bayelsa — Yenagoa'),
    ('Makurdi', 'Benue — Makurdi'),
    ('Maiduguri', 'Borno — Maiduguri'),
    ('Calabar', 'Cross River — Calabar'),
    ('Asaba', 'Delta — Asaba'),
    ('Abakaliki', 'Ebonyi — Abakaliki'),
    ('Benin City', 'Edo — Benin City'),
    ('Ado-Ekiti', 'Ekiti — Ado-Ekiti'),
    ('Enugu', 'Enugu — Enugu'),
    ('Abuja', 'Federal Capital Territory — Abuja'),
    ('Gombe', 'Gombe — Gombe'),
    ('Owerri', 'Imo — Owerri'),
    ('Dutse', 'Jigawa — Dutse'),
    ('Kaduna', 'Kaduna — Kaduna'),
    ('Kano', 'Kano — Kano'),
    ('Katsina', 'Katsina — Katsina'),
    ('Birnin Kebbi', 'Kebbi — Birnin Kebbi'),
    ('Lokoja', 'Kogi — Lokoja'),
    ('Ilorin', 'Kwara — Ilorin'),
    ('Lagos', 'Lagos — Lagos'),
    ('Lafia', 'Nasarawa — Lafia'),
    ('Minna', 'Niger — Minna'),
    ('Abeokuta', 'Ogun — Abeokuta'),
    ('Akure', 'Ondo — Akure'),
    ('Osogbo', 'Osun — Osogbo'),
    ('Ibadan', 'Oyo — Ibadan'),
    ('Jos', 'Plateau — Jos'),
    ('Port Harcourt', 'Rivers — Port Harcourt'),
    ('Sokoto', 'Sokoto — Sokoto'),
    ('Jalingo', 'Taraba — Jalingo'),
    ('Damaturu', 'Yobe — Damaturu'),
    ('Gusau', 'Zamfara — Gusau'),
)


class TripSearchForm(forms.Form):
    origin = forms.ChoiceField(
        choices=(('', 'Select a state'),) + NIGERIAN_STATES,
        widget=forms.Select(attrs={'aria-label': 'Departure state'})
    )
    destination = forms.ChoiceField(
        choices=(('', 'Select a state'),) + NIGERIAN_STATES,
        widget=forms.Select(attrs={'aria-label': 'Destination state'})
    )
    travel_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    passengers = forms.IntegerField(
        required=False, min_value=1, max_value=6, initial=1,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 6})
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        locations = {
            value.casefold(): (value, label)
            for value, label in NIGERIAN_STATES
        }
        for origin, destination in Route.objects.filter(
            is_active=True
        ).values_list('origin', 'destination'):
            locations.setdefault(origin.casefold(), (origin, origin))
            locations.setdefault(destination.casefold(), (destination, destination))
        choices = sorted(locations.values(), key=lambda item: item[1].casefold())
        self.fields['origin'].choices = (('', 'Select a location'),) + tuple(choices)
        self.fields['destination'].choices = (
            ('', 'Select a location'),
        ) + tuple(choices)

    def clean_travel_date(self):
        travel_date = self.cleaned_data['travel_date']
        if travel_date and travel_date < timezone.localdate():
            raise forms.ValidationError("Travel date cannot be in the past.")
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
