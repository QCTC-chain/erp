from django.urls import path
from . import views

urlpatterns = [
    path("open/v1/auth/token", views.auth_token),
    path("open/v1/auth/token/", views.auth_token),
    path("open/v1/capabilities", views.capabilities),
    path("open/v1/capabilities/", views.capabilities),
]
