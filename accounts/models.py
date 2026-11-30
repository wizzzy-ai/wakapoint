from django.contrib.auth.models import AbstractUser
from django.contrib.auth.models import UserManager as DjangoUserManager
from django.db import models
from django.utils import timezone


class UserManager(DjangoUserManager):
    def create_superuser(self, *args, **extra_fields):
        extra_fields.setdefault('role', 'ADMIN')
        return super().create_superuser(*args, **extra_fields)


class User(AbstractUser):
    ROLE_CHOICES = (
        ('ADMIN', 'Administrator'),
        ('PASSENGER', 'Passenger'),
    )
    full_name = models.CharField(max_length=150)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20)
    role = models.CharField(max_length=15, choices=ROLE_CHOICES, default='PASSENGER')

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username', 'full_name', 'phone']

    def is_admin_user(self):
        return self.role == 'ADMIN' or self.is_superuser

    def __str__(self):
        return f"{self.full_name} ({self.role})"


class EmailVerificationCode(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='email_verification',
    )
    code_hash = models.CharField(max_length=128)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)

    @property
    def is_expired(self):
        return timezone.now() >= self.expires_at