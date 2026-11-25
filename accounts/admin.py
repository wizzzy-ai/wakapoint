from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .admin_permissions import AdminRoleRequiredMixin
from .models import User


@admin.register(User)
class AccountAdmin(AdminRoleRequiredMixin, UserAdmin):
    list_display = ('email', 'full_name', 'phone', 'role', 'is_active', 'is_staff')
    list_filter = ('role', 'is_active', 'is_staff')
    search_fields = ('email', 'full_name', 'phone', 'username')
    ordering = ('email',)
    fieldsets = UserAdmin.fieldsets + (
        ('Transport account', {'fields': ('full_name', 'phone', 'role')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Transport account', {'fields': ('full_name', 'email', 'phone', 'role')}),
    )
