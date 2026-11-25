from django.urls import path

from . import views


app_name = 'transport'

urlpatterns = [
    path('manage/', views.management_home, name='management_home'),
    path('manage/routes/', views.route_list, name='route_list'),
    path('manage/routes/new/', views.route_create, name='route_create'),
    path('manage/routes/<int:pk>/edit/', views.route_update, name='route_update'),
    path(
        'manage/routes/<int:pk>/toggle-active/',
        views.route_toggle_active,
        name='route_toggle_active',
    ),
    path('manage/buses/', views.bus_list, name='bus_list'),
    path('manage/buses/new/', views.bus_create, name='bus_create'),
    path('manage/buses/<int:pk>/edit/', views.bus_update, name='bus_update'),
    path(
        'manage/buses/<int:pk>/toggle-active/',
        views.bus_toggle_active,
        name='bus_toggle_active',
    ),
    path('manage/schedules/', views.schedule_list, name='schedule_list'),
    path('manage/schedules/new/', views.schedule_create, name='schedule_create'),
    path('manage/schedules/<int:pk>/edit/', views.schedule_update, name='schedule_update'),
    path(
        'manage/schedules/<int:pk>/cancel/',
        views.schedule_cancel,
        name='schedule_cancel',
    ),
    path(
        'manage/schedules/<int:pk>/complete/',
        views.schedule_complete,
        name='schedule_complete',
    ),
]
