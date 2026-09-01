from django.urls import path

from comments.views import CommentsView

urlpatterns = [
    path("<uuid:comment_id>/", CommentsView.as_view(), name="comments"),
]
