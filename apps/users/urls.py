from django.urls import path
from apps.users import views

urlpatterns = [
    path("register/", views.register, name="auth-register"),
    path("login/", views.login, name="auth-login"),
    path("logout/", views.logout, name="auth-logout"),
    path("profile/", views.profile, name="auth-profile"),
    path("delete/", views.delete_account, name="auth-delete"),
]
