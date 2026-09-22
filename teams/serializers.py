from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from shared.serializers.pagination import PaginatedSerializer
from teams.models import Team, TeamMembership, TeamRole
from users.serializers import UserMinimalSerializer


class TeamMemberReadSerializer(serializers.ModelSerializer):
    """Outputs user information along with their team role."""

    user = UserMinimalSerializer(read_only=True)

    class Meta:
        model = TeamMembership
        fields = ["id", "user", "role", "joined_at"]
        read_only_fields = fields


class TeamWithMembersSerializer(serializers.ModelSerializer):
    """Used for endpoints returning full team info + members list."""

    members = TeamMemberReadSerializer(source="memberships", many=True, read_only=True)

    class Meta:
        model = Team
        fields = [
            "id",
            "name",
            "members",
        ]
        read_only_fields = fields


class TeamMemberAddSerializer(serializers.Serializer):
    email = serializers.EmailField()
    role = serializers.ChoiceField(
        choices=[TeamRole.MEMBER, TeamRole.ADMIN], default=TeamRole.MEMBER
    )


class TeamMemberUpdateRoleSerializer(serializers.Serializer):
    """Allows changing a member's role (admin/member)."""

    role = serializers.ChoiceField(
        choices=[TeamRole.ADMIN, TeamRole.MEMBER],
        required=True,
    )


class TeamListSerializer(serializers.ModelSerializer):
    created_by = UserMinimalSerializer(read_only=True)

    class Meta:
        model = Team
        fields = ["id", "name", "created_by", "created_at"]
        read_only_fields = fields


class TeamDetailSerializer(serializers.ModelSerializer):
    """Detailed info about a single team with member count and attachments."""

    created_by = UserMinimalSerializer(read_only=True)
    member_count = serializers.SerializerMethodField()
    file_ids = serializers.ListField(
        child=serializers.UUIDField(), read_only=True, default=list
    )

    class Meta:
        model = Team
        fields = [
            "id",
            "name",
            "created_by",
            "created_at",
            "member_count",
            "file_ids",
        ]
        read_only_fields = fields

    @extend_schema_field(serializers.IntegerField())
    def get_member_count(self, obj) -> int:
        return getattr(obj, "member_count", 0)


class TeamCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)


class TeamUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Team
        fields = ["id", "name", "created_at"]
        read_only_fields = ["id", "created_at"]


class TransferTeamOwnershipSerializer(serializers.Serializer):
    new_owner_id = serializers.UUIDField()
    role = serializers.ChoiceField(
        choices=[TeamRole.MEMBER, TeamRole.ADMIN], default=TeamRole.ADMIN
    )


class TeamShortInfoSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    name = serializers.CharField(read_only=True)


class PaginatedTeamListSerializer(PaginatedSerializer):
    items = TeamListSerializer(many=True)
