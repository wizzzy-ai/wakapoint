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

    def clean(self):
        cleaned_data = super().clean()
        email = cleaned_data.get('username')
        if email:
            user = User.objects.filter(email__iexact=email).first()
            if user and not user.is_active:
                self.add_error(
                    None,
                    'Verify your email address with the code we sent before logging in.',
                )
        return cleaned_data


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
