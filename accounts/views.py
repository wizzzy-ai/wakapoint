from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.contrib import messages
from django.shortcuts import redirect, render

from .forms import PassengerAuthenticationForm, PassengerRegistrationForm


class PassengerLoginView(LoginView):
    template_name = 'accounts/login.html'
    authentication_form = PassengerAuthenticationForm
    redirect_authenticated_user = True
    extra_context = {'body_route': 'auth'}


def register(request):
    if request.user.is_authenticated:
        return redirect('dashboard:overview')

    form = PassengerRegistrationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, 'Your passenger account has been created.')
        return redirect('dashboard:overview')
    return render(request, 'accounts/register.html', {
        'form': form,
        'body_route': 'auth',
    })


@login_required
def profile(request):
    return render(request, 'dashboard/profile.html', {'active_page': 'profile'})
