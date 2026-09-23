from rest_framework import serializers

from projects.serializers import ProjectShortInfoSerializer
from shared.serializers.pagination import PaginatedSerializer, PaginationQuerySerializer
from sprints.models import Sprint, SprintStatus
from users.serializers import UserMinimalSerializer


class SprintCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Sprint
        fields = ["name", "goal", "start_date", "end_date"]

    def validate(self, attrs):
        start_date = attrs.get("start_date", getattr(self.instance, "start_date", None))
        end_date = attrs.get("end_date", getattr(self.instance, "end_date", None))

        if start_date and end_date and start_date > end_date:
            raise serializers.ValidationError(
                {"end_date": "End date must be after or equal to start date."}
            )
        return attrs


class SprintResponseSerializer(serializers.ModelSerializer):
    created_by = UserMinimalSerializer(read_only=True)
    project = ProjectShortInfoSerializer(read_only=True)

    class Meta:
        model = Sprint
        fields = [
            "id",
            "project",
            "name",
            "goal",
            "start_date",
            "end_date",
            "status",
            "created_by",
        ]
        read_only_fields = fields


class SprintMinimalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Sprint
        fields = ["id", "name", "goal", "start_date", "end_date", "status"]
        read_only_fields = fields


class SprintQuerySerializer(PaginationQuerySerializer):
    status = serializers.ChoiceField(
        choices=SprintStatus.choices,
        required=False,
        default=None,
    )


class PaginatedSprintListSerializer(PaginatedSerializer):
    items = SprintResponseSerializer(many=True)
