from django.urls import path

from authentication.views import (
    LoginProxyView,
    RefreshTokenProxyView,
    RegisterProxyView,
    LogoutTokenProxyView,
    LogoutAllTokenProxyView
)

urlpatterns = [
    path("register/", RegisterProxyView.as_view(), name="auth-register"),
    path("login/", LoginProxyView.as_view(), name="auth-login"),
    path("refresh/", RefreshTokenProxyView.as_view(), name="auth-refresh"),
    path("logout/", LogoutTokenProxyView.as_view(), name="auth-logout"),
    path("logout/all/", LogoutAllTokenProxyView.as_view(), name="auth-logout-all"),
]

