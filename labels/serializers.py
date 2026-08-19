from rest_framework import serializers

from labels.models import Label, hex_color_validator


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
    class Meta:
        model = Label
        fields = ["id", "project", "name", "color"]
        read_only_fields = fields
