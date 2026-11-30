import logging
import secrets
import smtplib
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth.views import LoginView
from django.core.exceptions import ObjectDoesNotExist
from django.core.mail import send_mail
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django.views.decorators.http import require_POST

from .forms import (
    AdminPasswordResetForm,
    EmailVerificationCodeForm,
    LoginForm,
    PassengerAuthenticationForm,
    PassengerProfileForm,
    PassengerRegistrationForm,
    PasswordResetRequestForm,
    VerificationResendForm,
)
from .models import EmailVerificationCode
from .permissions import admin_required


User = get_user_model()
logger = logging.getLogger(__name__)
VERIFICATION_CODE_TTL = timedelta(minutes=15)
VERIFICATION_CODE_MAX_ATTEMPTS = 5


def _issue_verification_code(user):
    code = f'{secrets.randbelow(1_000_000):06d}'
    EmailVerificationCode.objects.update_or_create(
        user=user,
        defaults={
            'code_hash': make_password(code),
            'expires_at': timezone.now() + VERIFICATION_CODE_TTL,
            'attempts': 0,
        },
    )
    return code


def _send_verification_code(user, code):
    try:
        sent = send_mail(
            subject='Verify your Wakapoint email address',
            message=(
                f'Your Wakapoint verification code is {code}.\n\n'
                'It expires in 15 minutes. If you did not create an account, '
                'you can ignore this email.'
            ),
            from_email=None,
            recipient_list=[user.email],
            fail_silently=False,
        )
    except (OSError, smtplib.SMTPException):
        logger.exception('Could not send an email verification code.')
        return False
    if sent != 1:
        logger.error('Email backend did not send the verification email.')
        return False
    return True


class PassengerLoginView(LoginView):
    form_class = PassengerAuthenticationForm
    template_name = 'accounts/login.html'

    def get_success_url(self):
        if self.request.user.is_admin_user():
            return reverse('dashboard:admin_overview')
        return super().get_success_url()


def register(request):
    if request.user.is_authenticated:
        return redirect('dashboard:overview')

    form = PassengerRegistrationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save(commit=False)
        user.is_active = False
        user.save()
        code = _issue_verification_code(user)
        if _send_verification_code(user, code):
            messages.success(
                request,
                'We sent a six-digit verification code to your email address.',
            )
        else:
            messages.error(
                request,
                'Your account was created, but the verification email could not '
                'be sent. Check the email configuration and request a new code.',
            )
        return redirect('accounts:verify_email')
    return render(request, 'accounts/register.html', {
        'form': form,
        'body_route': 'auth',
    })


def verify_email(request):
    form = EmailVerificationCodeForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        email = form.cleaned_data['email']
        user = User.objects.filter(email__iexact=email, is_active=False).first()
        verification = EmailVerificationCode.objects.filter(user=user).first() if user else None
        if verification is None or verification.is_expired:
            form.add_error(None, 'That code is invalid or expired. Request a new one.')
        elif verification.attempts >= VERIFICATION_CODE_MAX_ATTEMPTS:
            form.add_error(None, 'Too many attempts. Request a new verification code.')
        elif not check_password(form.cleaned_data['code'], verification.code_hash):
            verification.attempts += 1
            verification.save(update_fields=['attempts'])
            form.add_error(None, 'That code is invalid or expired. Request a new one.')
        else:
            user.is_active = True
            user.save(update_fields=['is_active'])
            verification.delete()
            messages.success(request, 'Your email is verified. You can now log in.')
            return redirect('accounts:login')
    return render(request, 'accounts/verify_email.html', {
        'form': form,
        'resend_form': VerificationResendForm(),
        'body_route': 'auth',
    })


@require_POST
def resend_verification_code(request):
    form = VerificationResendForm(request.POST)
    if form.is_valid():
        user = User.objects.filter(
            email__iexact=form.cleaned_data['email'],
            is_active=False,
        ).first()
        if user is not None:
            code = _issue_verification_code(user)
            if not _send_verification_code(user, code):
                messages.error(
                    request,
                    'The verification email could not be sent. Check the email '
                    'configuration and try again.',
                )
                return redirect('accounts:verify_email')
    messages.success(
        request,
        'If that email belongs to an unverified account, a new code has been sent.',
    )
    return redirect('accounts:verify_email')


@login_required
def profile(request):
    if request.method == 'POST':
        form = PassengerProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your profile has been updated.')
            return redirect('accounts:profile')
    else:
        form = PassengerProfileForm(instance=request.user)
    return render(request, 'dashboard/profile.html', {
        'form': form,
        'active_page': 'profile',
        'body_route': 'app',
    })


def login_view(request):
    if request.method == "POST":
        form = LoginForm(request.POST)
        if form.is_valid():
            identifier = form.cleaned_data["identifier"].strip()
            password = form.cleaned_data["password"]

            user = None
            try:
                user = User.objects.get(email__iexact=identifier)
            except ObjectDoesNotExist:
                try:
                    user = User.objects.get(username=identifier)
                except ObjectDoesNotExist:
                    user = None

            authenticated_user = authenticate(
                request,
                username=user.email if user else identifier,
                password=password,
            )
            if authenticated_user is not None:
                login(request, authenticated_user)
                if authenticated_user.is_admin_user():
                    return redirect("dashboard:home")
                messages.success(request, "You are logged in.")
                return redirect("/")
            form.add_error(None, "Invalid email/username or password.")
    else:
        form = LoginForm()
    return render(request, "accounts/login.html", {"form": form})


@require_POST
def logout_view(request):
    logout(request)
    messages.success(request, "You have been logged out.")
    return redirect("accounts:login")


def password_reset_request(request):
    form = PasswordResetRequestForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        email = form.cleaned_data["email"]
        try:
            user = User.objects.get(email__iexact=email)
        except User.DoesNotExist:
            user = None

        if user is not None and user.is_active:
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            reset_path = reverse(
                "accounts:password_reset_confirm",
                kwargs={"uidb64": uid, "token": token},
            )
            send_mail(
                subject="Wakapoint password reset",
                message=f"Use this link to reset your password:\n{reset_path}",
                from_email=None,
                recipient_list=[user.email],
            )

        messages.success(
            request,
            "If that email exists, password-reset instructions were generated.",
        )
        return redirect("accounts:login")
    return render(request, "accounts/password_reset.html", {"form": form})


@admin_required
def admin_password_reset(request):
    form = AdminPasswordResetForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            user = User.objects.get(email__iexact=form.cleaned_data["email"])
        except User.DoesNotExist:
            form.add_error("email", "No account exists with this email.")
        else:
            user.set_password(form.cleaned_data["new_password"])
            user.save(update_fields=["password"])
            messages.success(request, f"Password reset for {user.email}.")
            return redirect("accounts:admin_password_reset")
    return render(
        request,
        "accounts/admin_password_reset.html",
        {"form": form},
    )
