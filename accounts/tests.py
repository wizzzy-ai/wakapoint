import re
from urllib.parse import urlparse

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse

from .forms import PassengerRegistrationForm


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
