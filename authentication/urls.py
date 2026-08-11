from django.urls import path

from authentication.views import (
    RegisterProxyView,
)

urlpatterns = [path("register/", RegisterProxyView.as_view(), name="auth-register")]
