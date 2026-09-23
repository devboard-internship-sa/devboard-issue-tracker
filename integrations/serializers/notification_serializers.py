from rest_framework import serializers

from shared.serializers.pagination import PaginatedSerializer, PaginationQuerySerializer


class NotificationResponseSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    user_id = serializers.UUIDField(read_only=True)
    event_type = serializers.CharField(read_only=True)
    title = serializers.CharField(read_only=True)
    body = serializers.CharField(allow_null=True, required=False, read_only=True)
    data = serializers.DictField(read_only=True)
    is_read = serializers.BooleanField(read_only=True)
    read_at = serializers.DateTimeField(allow_null=True, required=False, read_only=True)
    created_at = serializers.DateTimeField(read_only=True)


class UnreadCountResponseSerializer(serializers.Serializer):
    unread_count = serializers.IntegerField(read_only=True)


class MarkAllReadResponseSerializer(serializers.Serializer):
    updated_count = serializers.IntegerField(read_only=True)


class PaginatedNotificationSerializer(PaginatedSerializer):
    items = NotificationResponseSerializer(many=True)


class NotificationQuerySerializer(PaginationQuerySerializer):
    is_read = serializers.BooleanField(required=False, allow_null=True)
