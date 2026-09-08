from rest_framework import serializers

from projects.models import Project, ProjectMembership, ProjectRole
from teams.serializers import TeamShortInfoSerializer
from users.serializers import UserMinimalSerializer


class ProjectCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Project
        fields = ["name", "key", "description"]


class ProjectUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Project
        fields = ["name", "description"]


class ProjectShortInfoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Project
        fields = ["id", "name", "key", "description"]
        read_only_fields = fields


class ProjectListSerializer(serializers.ModelSerializer):
    team = TeamShortInfoSerializer(read_only=True)
    created_by = UserMinimalSerializer(read_only=True)

    class Meta:
        model = Project
        fields = [
            "id",
            "name",
            "key",
            "description",
            "team",
            "created_by",
            "created_at",
        ]
        read_only_fields = fields


class ProjectDetailSerializer(ProjectListSerializer):
    """Detailed view for a single project including attachments."""

    file_ids = serializers.ListField(
        child=serializers.UUIDField(), read_only=True, default=list
    )

    class Meta(ProjectListSerializer.Meta):
        fields = ProjectListSerializer.Meta.fields + ["file_ids"]
        read_only_fields = fields


class ProjectMemberReadSerializer(serializers.ModelSerializer):
    """Outputs user profile information alongside project role."""

    user = UserMinimalSerializer(read_only=True)

    class Meta:
        model = ProjectMembership
        fields = ["id", "user", "role", "assigned_at"]
        read_only_fields = fields


class ProjectWithMembersSerializer(serializers.ModelSerializer):
    members = ProjectMemberReadSerializer(
        source="memberships", many=True, read_only=True
    )

    class Meta:
        model = Project
        fields = [
            "id",
            "name",
            "key",
            "members",
        ]
        read_only_fields = fields


class ProjectMemberAddSerializer(serializers.Serializer):
    user_id = serializers.UUIDField()
    role = serializers.ChoiceField(
        choices=[
            ProjectRole.VIEWER,
            ProjectRole.CONTRIBUTOR,
            ProjectRole.PROJECT_ADMIN,
        ],
        default=ProjectRole.VIEWER,
    )


class ProjectMemberUpdateRoleSerializer(serializers.Serializer):
    """Allows changing a member's role (viewer, contributor, project admin)."""

    role = serializers.ChoiceField(
        choices=[
            ProjectRole.VIEWER,
            ProjectRole.CONTRIBUTOR,
            ProjectRole.PROJECT_ADMIN,
        ],
        required=True,
    )


class TransferProjectOwnershipSerializer(serializers.Serializer):
    new_owner_id = serializers.UUIDField()
    role = serializers.ChoiceField(
        choices=[
            ProjectRole.VIEWER,
            ProjectRole.CONTRIBUTOR,
            ProjectRole.PROJECT_ADMIN,
        ],
        default=ProjectRole.PROJECT_ADMIN,
    )
