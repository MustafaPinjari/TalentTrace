from django.urls import path

from .views import CsrfCookieView, CurrentUserProfileView, EmailLoginView, LogoutView

app_name = "accounts"

urlpatterns = [
    path("csrf/", CsrfCookieView.as_view(), name="csrf"),
    path("login/", EmailLoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("me/", CurrentUserProfileView.as_view(), name="me"),
]
