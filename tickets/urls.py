from django.urls import path

from tickets.views import TicketsChildrenView, TicketsView

urlpatterns = [
    path("<uuid:ticket_id>", TicketsView.as_view(), name="tickets"),
    path(
        "<uuid:ticket_id>/children",
        TicketsChildrenView.as_view(),
        name="tickets_children",
    ),
]
