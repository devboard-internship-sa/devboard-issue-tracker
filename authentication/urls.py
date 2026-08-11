from django.urls import path

from authentication.views import (
    ChangePasswordProxyView,
    DeleteUserProxyView,
    LoginProxyView,
    LogoutAllTokenProxyView,
    LogoutTokenProxyView,
    RefreshTokenProxyView,
    RegisterProxyView,
    ResendEmailValidtionProxyView,
    ResetPasswordConfirmProxyView,
    ResetPasswordProxyView,
    ValidateEmailProxyView,
)

urlpatterns = [
    path("register/", RegisterProxyView.as_view(), name="auth-register"),
    path("login/", LoginProxyView.as_view(), name="auth-login"),
    path("refresh/", RefreshTokenProxyView.as_view(), name="auth-refresh"),
    path("logout/", LogoutTokenProxyView.as_view(), name="auth-logout"),
    path("logout/all/", LogoutAllTokenProxyView.as_view(), name="auth-logout-all"),
    path(
        "email/validate",
        ValidateEmailProxyView.as_view(),
        name="auth-email-validate",
    ),
    path(
        "email/resend-validation",
        ResendEmailValidtionProxyView.as_view(),
        name="auth-email-resend-validation",
    ),
    path(
        "password/change",
        ChangePasswordProxyView.as_view(),
        name="auth-password-change",
    ),
    path(
        "password/reset",
        ResetPasswordProxyView.as_view(),
        name="auth-password-reset",
    ),
    path(
        "password/reset-confirm",
        ResetPasswordConfirmProxyView.as_view(),
        name="auth-password-reset-confirm",
    ),
    path(
        "delete/<uuid:user_id>/", DeleteUserProxyView.as_view(), name="auth-delete-user"
    ),
]
