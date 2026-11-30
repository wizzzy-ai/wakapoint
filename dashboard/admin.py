from django.contrib import admin

from accounts.admin_permissions import AdminRoleRequiredMixin

from .models import Notification


@admin.register(Notification)
class NotificationAdmin(AdminRoleRequiredMixin, admin.ModelAdmin):
    list_display = ('title', 'recipient', 'created_at', 'is_read')
    list_filter = ('is_read', 'created_at')
    search_fields = ('title', 'message', 'recipient__email', 'recipient__full_name')
    list_select_related = ('recipient',)
