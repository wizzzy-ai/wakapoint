from django.contrib.auth.views import LogoutView
from django.urls import path

from .views import PassengerLoginView, profile, register

app_name = 'accounts'

urlpatterns = [
    path('login/', PassengerLoginView.as_view(), name='login'),
    path('register/', register, name='register'),
    path('logout/', LogoutView.as_view(next_page='dashboard:home'), name='logout'),
    path('profile/', profile, name='profile'),
]
