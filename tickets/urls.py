from django.urls import path

from comments.views import TicketCommentsView
from labels.views import TicketAddLabelView, TicketDetachLabelView
from tickets.views import TicketsChildrenView, TicketsView

urlpatterns = [
    path("<uuid:ticket_id>/", TicketsView.as_view(), name="tickets"),
    path(
        "<uuid:ticket_id>/children/",
        TicketsChildrenView.as_view(),
        name="tickets_children",
    ),
    path(
        "<uuid:ticket_id>/labels/",
        TicketAddLabelView.as_view(),
        name="tickets_labels",
    ),
    path(
        "<uuid:ticket_id>/comments/",
        TicketCommentsView.as_view(),
        name="tickets_comments",
    ),
    path(
        "<uuid:ticket_id>/labels/<uuid:label_id>/",
        TicketDetachLabelView.as_view(),
        name="tickets_labels_remove",
    ),
]
