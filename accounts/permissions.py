from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.views import View


def admin_required(view_func):
    @wraps(view_func)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if not request.user.is_admin_user():
            raise PermissionDenied("Administrator access required.")
        return view_func(request, *args, **kwargs)

    return wrapped


class AdminRequiredMixin(View):
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if not request.user.is_admin_user():
            raise PermissionDenied("Administrator access required.")
        return super().dispatch(request, *args, **kwargs)
