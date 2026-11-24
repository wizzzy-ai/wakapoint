from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password

from .models import User


class PassengerAuthenticationForm(AuthenticationForm):
    username = forms.EmailField(
        label='Email address',
        widget=forms.EmailInput(attrs={
            'autocomplete': 'email',
            'autofocus': True,
            'class': 'form-control',
        }),
    )


class PassengerRegistrationForm(forms.ModelForm):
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

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = user.email
        user.role = 'PASSENGER'
        user.set_password(self.cleaned_data['password1'])
        if commit:
            user.save()
        return user
