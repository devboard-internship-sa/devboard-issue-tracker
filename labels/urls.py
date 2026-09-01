from django.urls import path

from labels.views import LabelsView

urlpatterns = [
    path("<uuid:label_id>/", LabelsView.as_view(), name="labels"),
]
