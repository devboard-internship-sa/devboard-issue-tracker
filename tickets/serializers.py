from rest_framework import serializers

from labels.serializers import LabelMinimalSerializer
from projects.serializers import ProjectShortInfoSerializer
from sprints.serializers import SprintMinimalSerializer
from tickets.models import Ticket
from users.serializers import UserMinimalSerializer


class TicketCreateUpdateSerializer(serializers.ModelSerializer):
    label_ids = serializers.ListField(
        child=serializers.UUIDField(), required=False, default=list
    )
    assignee_id = serializers.UUIDField(required=False, allow_null=True)
    sprint_id = serializers.UUIDField(required=False, allow_null=True)
    parent_id = serializers.UUIDField(required=False, allow_null=True)

    class Meta:
        model = Ticket
        fields = [
            "type",
            "title",
            "description",
            "status",
            "priority",
            "story_points",
            "label_ids",
            "assignee_id",
            "sprint_id",
            "parent_id",
        ]
        extra_kwargs = {
            "description": {"required": False, "allow_blank": True},
            "story_points": {"required": False, "allow_null": True},
        }


class TicketMinimalSerializer(serializers.ModelSerializer):
    assignee = UserMinimalSerializer(read_only=True)
    labels = LabelMinimalSerializer(many=True, read_only=True)

    class Meta:
        model = Ticket
        fields = [
            "id",
            "number",
            "type",
            "title",
            "description",
            "status",
            "priority",
            "story_points",
            "labels",
            "assignee",
            "parent_id",
        ]
        read_only_fields = fields


class TicketListSerializer(serializers.ModelSerializer):
    project = ProjectShortInfoSerializer(read_only=True)
    sprint = SprintMinimalSerializer(read_only=True)
    labels = LabelMinimalSerializer(many=True, read_only=True)
    assignee = UserMinimalSerializer(read_only=True)
    created_by = UserMinimalSerializer(read_only=True)

    class Meta:
        model = Ticket
        fields = [
            "id",
            "project",
            "number",
            "type",
            "title",
            "description",
            "status",
            "priority",
            "story_points",
            "sprint",
            "labels",
            "assignee",
            "created_by",
            "parent",
            "updated_at",
            "closed_at",
        ]

        read_only_fields = fields


class TicketDetailSerializer(TicketListSerializer):
    """Used for getting a ticket with parent & children."""

    parent = TicketMinimalSerializer(read_only=True)
    children = TicketMinimalSerializer(many=True, read_only=True)

    class Meta(TicketListSerializer.Meta):
        fields = TicketListSerializer.Meta.fields + ["children"]


class BoardViewSerializer(serializers.Serializer):
    to_do = TicketMinimalSerializer(many=True)
    in_progress = TicketMinimalSerializer(many=True)
    done = TicketMinimalSerializer(many=True)


class TicketBulkUpdateSerializer(serializers.ModelSerializer):
    ticket_ids = serializers.ListField(
        child=serializers.UUIDField(),
        allow_empty=False,
        help_text="List of Ticket UUIDs to update",
    )

    class Meta:
        model = Ticket
        fields = [
            "ticket_ids",
            "status",
            "priority",
            "sprint",
            "assignee",
        ]
