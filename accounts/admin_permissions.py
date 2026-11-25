from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.urls import reverse


def admin_required(view_func):
    @wraps(view_func)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(
                request.get_full_path(),
                login_url=reverse('accounts:login'),
            )
        if not request.user.is_admin_user():
            raise PermissionDenied('Administrator access required.')
        return view_func(request, *args, **kwargs)

    return wrapped


class AdminRoleRequiredMixin:
    def _has_admin_role(self, request):
        return request.user.is_authenticated and request.user.is_admin_user()

    def has_module_permission(self, request):
        return (
            self._has_admin_role(request)
            and super().has_module_permission(request)
        )

    def has_view_permission(self, request, obj=None):
        return self._has_admin_role(request) and super().has_view_permission(request, obj)

    def has_add_permission(self, request):
        return self._has_admin_role(request) and super().has_add_permission(request)

    def has_change_permission(self, request, obj=None):
        return (
            self._has_admin_role(request)
            and super().has_change_permission(request, obj)
        )

    def has_delete_permission(self, request, obj=None):
        return (
            self._has_admin_role(request)
            and super().has_delete_permission(request, obj)
        )
