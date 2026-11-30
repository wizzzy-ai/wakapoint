import re
from datetime import timedelta
from urllib.parse import urlparse

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .forms import PassengerRegistrationForm
from .models import EmailVerificationCode


User = get_user_model()


class AdministratorAccountTests(TestCase):
    def test_createsuperuser_creates_an_admin_role_account_that_can_log_in(self):
        admin = User.objects.create_superuser(
            username='admin@example.com',
            email='admin@example.com',
            password='SecureAdminPass123!',
            full_name='Test Administrator',
            phone='08000000000',
        )

        self.assertEqual(admin.role, 'ADMIN')
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)

        response = self.client.post(
            reverse('accounts:login'),
            {'username': admin.email, 'password': 'SecureAdminPass123!'},
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['user'].is_admin_user())
        self.assertEqual(response.request['PATH_INFO'], '/dashboard/admin/')


class PassengerRegistrationTests(TestCase):
    def test_registration_requires_eight_characters_and_hashes_password(self):
        short_password = PassengerRegistrationForm(data={
            'full_name': 'Test Traveller',
            'email': 'new@example.com',
            'phone': '08000000000',
            'password1': 'short',
            'password2': 'short',
        })
        self.assertFalse(short_password.is_valid())

        form = PassengerRegistrationForm(data={
            'full_name': 'Test Traveller',
            'email': 'new@example.com',
            'phone': '08000000000',
            'password1': 'ValidPass123!',
            'password2': 'ValidPass123!',
        })
        self.assertTrue(form.is_valid(), form.errors)
        user = form.save()

        self.assertEqual(user.role, 'PASSENGER')
        self.assertNotEqual(user.password, 'ValidPass123!')
        self.assertTrue(user.check_password('ValidPass123!'))
        self.assertEqual(user.phone, '+2348000000000')

    def test_login_accepts_phone_with_country_code(self):
        user = User.objects.create_user(
            username='phone@example.com',
            email='phone@example.com',
            password='SecurePhone123!',
            full_name='Phone Traveller',
            phone='+2348000000000',
        )

        response = self.client.post(reverse('accounts:login'), {
            'username': '8000000000',
            'phone_country_code': '+234',
            'password': 'SecurePhone123!',
        })

        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.client.session['_auth_user_id'], str(user.pk))

    def test_profile_save_updates_name_and_normalized_phone(self):
        user = User.objects.create_user(
            username='profile@example.com',
            email='profile@example.com',
            password='SecureProfile123!',
            full_name='Old Name',
            phone='08000000000',
        )
        self.client.force_login(user)

        response = self.client.post(reverse('accounts:profile'), {
            'full_name': 'New Name',
            'phone_country_code': '+234',
            'phone': '08012345678',
        })

        self.assertRedirects(response, reverse('accounts:profile'))
        user.refresh_from_db()
        self.assertEqual(user.full_name, 'New Name')
        self.assertEqual(user.phone, '+2348012345678')


@override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class EmailVerificationTests(TestCase):
    registration_data = {
        'full_name': 'Test Traveller',
        'email': 'new@example.com',
        'phone': '08000000000',
        'password1': 'ValidPass123!',
        'password2': 'ValidPass123!',
    }

    def test_registration_sends_code_and_requires_verification_before_login(self):
        response = self.client.post(
            reverse('accounts:register'),
            self.registration_data,
        )

        self.assertRedirects(response, reverse('accounts:verify_email'))
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['new@example.com'])
        self.assertIn('verification code', mail.outbox[0].body.lower())
        user = User.objects.get(email='new@example.com')
        self.assertFalse(user.is_active)
        verification = EmailVerificationCode.objects.get(user=user)
        code = re.search(r'\b\d{6}\b', mail.outbox[0].body).group()
        self.assertNotIn(code, verification.code_hash)

        response = self.client.post(
            reverse('accounts:login'),
            {'username': user.email, 'password': self.registration_data['password1']},
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

        response = self.client.post(
            reverse('accounts:verify_email'),
            {'email': user.email, 'code': code},
        )

        self.assertRedirects(response, reverse('accounts:login'))
        user.refresh_from_db()
        self.assertTrue(user.is_active)
        self.assertFalse(EmailVerificationCode.objects.filter(user=user).exists())
        response = self.client.post(
            reverse('accounts:login'),
            {'username': user.email, 'password': self.registration_data['password1']},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.client.session['_auth_user_id'], str(user.pk))

    def test_invalid_code_does_not_activate_account(self):
        self.client.post(reverse('accounts:register'), self.registration_data)
        user = User.objects.get(email='new@example.com')
        sent_code = re.search(r'\b\d{6}\b', mail.outbox[0].body).group()
        invalid_code = '000000' if sent_code != '000000' else '000001'

        response = self.client.post(
            reverse('accounts:verify_email'),
            {'email': user.email, 'code': invalid_code},
        )

        self.assertEqual(response.status_code, 200)
        user.refresh_from_db()
        self.assertFalse(user.is_active)
        verification = EmailVerificationCode.objects.get(user=user)
        self.assertEqual(verification.attempts, 1)

    def test_resend_sends_a_new_code_for_pending_account(self):
        self.client.post(reverse('accounts:register'), self.registration_data)
        user = User.objects.get(email='new@example.com')
        verification = EmailVerificationCode.objects.get(user=user)
        original_hash = verification.code_hash
        verification.attempts = 4
        verification.save(update_fields=['attempts'])

        response = self.client.post(
            reverse('accounts:resend_verification_code'),
            {'email': user.email},
        )

        self.assertRedirects(response, reverse('accounts:verify_email'))
        self.assertEqual(len(mail.outbox), 2)
        self.assertNotEqual(
            EmailVerificationCode.objects.get(user=user).code_hash,
            original_hash,
        )
        self.assertEqual(
            EmailVerificationCode.objects.get(user=user).attempts,
            0,
        )

    def test_expired_code_does_not_verify_account(self):
        self.client.post(reverse('accounts:register'), self.registration_data)
        user = User.objects.get(email='new@example.com')
        code = re.search(r'\b\d{6}\b', mail.outbox[0].body).group()
        verification = EmailVerificationCode.objects.get(user=user)
        verification.expires_at = timezone.now() - timedelta(seconds=1)
        verification.save(update_fields=['expires_at'])

        response = self.client.post(
            reverse('accounts:verify_email'),
            {'email': user.email, 'code': code},
        )

        self.assertEqual(response.status_code, 200)
        user.refresh_from_db()
        self.assertFalse(user.is_active)

    def test_verification_rejects_correct_code_after_five_wrong_attempts(self):
        self.client.post(reverse('accounts:register'), self.registration_data)
        user = User.objects.get(email='new@example.com')
        code = re.search(r'\b\d{6}\b', mail.outbox[0].body).group()
        invalid_code = '000000' if code != '000000' else '000001'

        for _ in range(5):
            self.client.post(
                reverse('accounts:verify_email'),
                {'email': user.email, 'code': invalid_code},
            )

        response = self.client.post(
            reverse('accounts:verify_email'),
            {'email': user.email, 'code': code},
        )

        self.assertEqual(response.status_code, 200)
        user.refresh_from_db()
        self.assertFalse(user.is_active)


@override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class PasswordResetTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='traveller@example.com',
            email='traveller@example.com',
            password='OldSecurePass123!',
            full_name='Test Traveller',
            phone='08000000000',
        )

    def test_password_reset_email_link_changes_password(self):
        response = self.client.post(
            reverse('accounts:password_reset'),
            {'email': self.user.email},
        )

        self.assertRedirects(response, reverse('accounts:password_reset_done'))
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('Reset your Wakapoint password', mail.outbox[0].subject)
        reset_url = re.search(r'http://testserver\S+', mail.outbox[0].body).group()
        reset_path = urlparse(reset_url).path
        response = self.client.get(reset_path, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Choose a new password')
        set_password_path = response.redirect_chain[-1][0] if response.redirect_chain else reset_path

        response = self.client.post(set_password_path, {
            'new_password1': 'NewSecurePass456!',
            'new_password2': 'NewSecurePass456!',
        })

        self.assertRedirects(
            response,
            reverse('accounts:password_reset_complete'),
        )
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('NewSecurePass456!'))
