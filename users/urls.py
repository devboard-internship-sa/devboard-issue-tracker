from django.urls import path
from users.views import UserView, UserListView

urlpatterns = [
    path("", UserListView.as_view(), name="user_list"),
    path("<uuid:user_id>", UserView.as_view(), name="user_detail"),
]
