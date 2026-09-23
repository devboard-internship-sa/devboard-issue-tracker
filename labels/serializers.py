from rest_framework import serializers

from labels.models import Label, hex_color_validator
from projects.serializers import ProjectShortInfoSerializer
from shared.serializers.pagination import PaginatedSerializer


class LabelCreateUpdateSerializer(serializers.ModelSerializer):
    color = serializers.CharField(
        max_length=9,
        validators=[hex_color_validator],
        default="#6B7280",
        required=False,
    )

    class Meta:
        model = Label
        fields = ["name", "color"]


class LabelResponseSerializer(serializers.ModelSerializer):
    project = ProjectShortInfoSerializer(read_only=True)

    class Meta:
        model = Label
        fields = ["id", "project", "name", "color"]
        read_only_fields = fields


class LabelMinimalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Label
        fields = ["id", "name", "color"]
        read_only_fields = fields


class AttachLabelToTicket(serializers.Serializer):
    label_id = serializers.UUIDField()


class PaginatedLabelListSerializer(PaginatedSerializer):
    items = LabelResponseSerializer(many=True)
