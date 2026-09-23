import enum

from rest_framework import serializers

from shared.serializers.pagination import PaginatedSerializer, PaginationQuerySerializer


class ChannelEventType(str, enum.Enum):
    SPRINT_STARTED = "sprint.started"
    SPRINT_COMPLETED = "sprint.completed"
    TICKET_ASSIGNED = "ticket.assigned"


class ChannelConfigCreateSerializer(serializers.Serializer):
    name = serializers.CharField(min_length=6, max_length=255, required=True)
    team_id = serializers.UUIDField(required=False, allow_null=True)
    provider = serializers.CharField(default="discord", required=False)
    webhook_url = serializers.CharField(
        required=False, allow_null=True, allow_blank=True
    )
    config = serializers.DictField(required=False, default=dict)
    events = serializers.ListField(
        child=serializers.ChoiceField(choices=ChannelEventType),
        required=False,
        default=list,
    )
    is_active = serializers.BooleanField(required=False, default=True)


class ChannelConfigUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(
        min_length=6, max_length=255, required=False, allow_null=True
    )
    provider = serializers.CharField(required=False, allow_null=True)
    webhook_url = serializers.CharField(
        required=False, allow_null=True, allow_blank=True
    )
    config = serializers.DictField(required=False, allow_null=True)
    events = serializers.ListField(
        child=serializers.ChoiceField(choices=ChannelEventType),
        required=False,
        allow_null=True,
    )
    is_active = serializers.BooleanField(required=False, allow_null=True)


class ChannelConfigResponseSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    project_id = serializers.UUIDField()
    team_id = serializers.UUIDField(allow_null=True)
    name = serializers.CharField()
    provider = serializers.CharField()
    webhook_url = serializers.CharField(allow_null=True)
    config = serializers.DictField()
    events = serializers.ListField(child=serializers.CharField())
    is_active = serializers.BooleanField()
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()


class PaginatedChannelConfigSerializer(PaginatedSerializer):
    items = ChannelConfigResponseSerializer(many=True)


class ChannelQuerySerializer(PaginationQuerySerializer):
    is_active = serializers.BooleanField(required=False, allow_null=True)
