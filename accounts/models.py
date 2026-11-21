from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    ROLE_CHOICES = (
        ('ADMIN', 'Administrator'),
        ('PASSENGER', 'Passenger'),
    )
    full_name = models.CharField(max_length=150)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20)
    role = models.CharField(max_length=15, choices=ROLE_CHOICES, default='PASSENGER')

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username', 'full_name', 'phone']

    def is_admin_user(self):
        return self.role == 'ADMIN' or self.is_superuser

    def __str__(self):
        return f"{self.full_name} ({self.role})"