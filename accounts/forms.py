from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password

from .phone import COUNTRY_CALLING_CODES, normalize_phone, split_phone
from .models import User


class PassengerAuthenticationForm(AuthenticationForm):
    username = forms.CharField(
        label='Email or phone number',
        widget=forms.TextInput(attrs={
            'autocomplete': 'username',
            'autofocus': True,
            'class': 'form-control',
            'placeholder': 'Email address or phone number',
        }),
    )
    phone_country_code = forms.ChoiceField(
        choices=COUNTRY_CALLING_CODES,
        required=False,
        initial='+234',
        label='Phone country/region',
        widget=forms.Select(attrs={'class': 'form-control'}),
    )

    def clean(self):
        identifier = self.cleaned_data.get('username', '').strip()
        password = self.cleaned_data.get('password')
        if not identifier or not password:
            return self.cleaned_data

        user = User.objects.filter(email__iexact=identifier).first()
        if user is None and '@' not in identifier:
            calling_code = self.cleaned_data.get('phone_country_code') or '+234'
            try:
                normalized_phone = normalize_phone(identifier, calling_code)
            except forms.ValidationError:
                normalized_phone = ''
            if normalized_phone:
                user = User.objects.filter(phone__iexact=normalized_phone).first()
            if user is None:
                user = User.objects.filter(phone__iexact=identifier).first()

        self.user_cache = authenticate(
            self.request,
            username=user.email if user else identifier,
            password=password,
        )
        if self.user_cache is None:
            raise forms.ValidationError(
                'Enter a valid email/phone number and password.',
                code='invalid_login',
            )
        self.confirm_login_allowed(self.user_cache)
        return self.cleaned_data


class PassengerProfileForm(forms.ModelForm):
    phone_country_code = forms.ChoiceField(
        choices=COUNTRY_CALLING_CODES,
        required=False,
        initial='+234',
        label='Country / region',
        widget=forms.Select(attrs={'class': 'form-control'}),
    )

    class Meta:
        model = User
        fields = ('full_name', 'phone')
        widgets = {
            'full_name': forms.TextInput(attrs={
                'autocomplete': 'name',
                'class': 'form-control',
            }),
            'phone': forms.TelInput(attrs={
                'autocomplete': 'tel-national',
                'class': 'form-control',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.phone:
            calling_code, local_number = split_phone(self.instance.phone)
            if calling_code:
                self.initial['phone_country_code'] = calling_code
                self.initial['phone'] = local_number
        if not self.is_bound:
            for field_name in ('full_name', 'phone_country_code', 'phone'):
                self.fields[field_name].widget.attrs['disabled'] = 'disabled'

    def clean_phone(self):
        phone = self.cleaned_data['phone']
        calling_code = self.cleaned_data.get('phone_country_code') or '+234'
        return normalize_phone(phone, calling_code)


class EmailVerificationCodeForm(forms.Form):
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'autocomplete': 'email',
            'class': 'form-control',
            'placeholder': 'name@example.com',
        }),
    )
    code = forms.RegexField(
        regex=r'^\d{6}$',
        error_messages={'invalid': 'Enter the six-digit code from your email.'},
        widget=forms.TextInput(attrs={
            'autocomplete': 'one-time-code',
            'inputmode': 'numeric',
            'maxlength': '6',
            'class': 'form-control',
            'placeholder': '123456',
        }),
    )


class VerificationResendForm(forms.Form):
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'autocomplete': 'email',
            'class': 'form-control',
            'placeholder': 'name@example.com',
        }),
    )


# Backwards-compatible name used by the account views.
LoginForm = PassengerAuthenticationForm


class PasswordResetRequestForm(forms.Form):
    email = forms.EmailField(
        label='Email address',
        widget=forms.EmailInput(attrs={
            'autocomplete': 'email',
            'class': 'form-control',
        }),
    )


class AdminPasswordResetForm(forms.Form):
    email = forms.EmailField(
        label='Account email',
        widget=forms.EmailInput(attrs={'class': 'form-control'}),
    )
    new_password = forms.CharField(
        label='New password',
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        validators=[validate_password],
    )


class PassengerRegistrationForm(forms.ModelForm):
    phone_country_code = forms.ChoiceField(
        choices=COUNTRY_CALLING_CODES,
        required=False,
        initial='+234',
        label='Country / region',
        widget=forms.Select(attrs={'class': 'form-control'}),
    )
    password1 = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={
            'autocomplete': 'new-password',
            'class': 'form-control',
        }),
    )
    password2 = forms.CharField(
        label='Confirm password',
        widget=forms.PasswordInput(attrs={
            'autocomplete': 'new-password',
            'class': 'form-control',
        }),
    )

    class Meta:
        model = User
        fields = ('full_name', 'email', 'phone')
        widgets = {
            'full_name': forms.TextInput(attrs={
                'autocomplete': 'name',
                'class': 'form-control',
            }),
            'email': forms.EmailInput(attrs={
                'autocomplete': 'email',
                'class': 'form-control',
            }),
            'phone': forms.TelInput(attrs={
                'autocomplete': 'tel',
                'class': 'form-control',
            }),
        }

    def clean_password1(self):
        password = self.cleaned_data['password1']
        validate_password(password, self.instance)
        return password

    def clean_password2(self):
        password1 = self.cleaned_data.get('password1')
        password2 = self.cleaned_data.get('password2')
        if password1 and password2 and password1 != password2:
            raise forms.ValidationError('The passwords do not match.')
        return password2

    def clean_phone(self):
        phone = self.cleaned_data['phone']
        calling_code = self.cleaned_data.get('phone_country_code') or '+234'
        return normalize_phone(phone, calling_code)

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = user.email
        user.role = 'PASSENGER'
        user.set_password(self.cleaned_data['password1'])
        if commit:
            user.save()
        return user
