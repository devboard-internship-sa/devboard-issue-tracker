from django.db import models
from rest_framework import serializers

from shared.serializers.pagination import PaginatedSerializer


class WebhookProviderEnum(models.TextChoices):
    GITHUB = "github", "GitHub"
    GITLAB = "gitlab", "GitLab"


class InboundWebhookCreateSerializer(serializers.Serializer):
    provider = serializers.ChoiceField(
        choices=WebhookProviderEnum.choices,
        default=WebhookProviderEnum.GITHUB,
        required=False,
    )


class InboundWebhookUpdateSerializer(serializers.Serializer):
    is_active = serializers.BooleanField(required=False, allow_null=True)
    regenerate_secret = serializers.BooleanField(required=False, default=False)


class InboundWebhookResponseSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    project_id = serializers.UUIDField(read_only=True)
    team_id = serializers.UUIDField(read_only=True)
    provider = serializers.CharField(read_only=True)
    is_active = serializers.BooleanField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)

    secret_token = serializers.CharField(
        allow_null=True, required=False, read_only=True
    )
    webhook_url = serializers.CharField(allow_null=True, required=False, read_only=True)


class PaginatedInboundWebhookSerializer(PaginatedSerializer):
    items = InboundWebhookResponseSerializer(many=True)
