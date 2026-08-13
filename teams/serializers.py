from rest_framework import serializers

from teams.models import Team, TeamMembership, TeamRole
from users.serializers import UserMinimalSerializer


class TeamMemberReadSerializer(serializers.ModelSerializer):
    """Outputs user information along with their team role."""

    user = UserMinimalSerializer(read_only=True)

    class Meta:
        model = TeamMembership
        fields = ["id", "user", "role", "joined_at"]
        read_only_fields = fields


class TeamMemberAddSerializer(serializers.Serializer):
    user_id = serializers.UUIDField()
    role = serializers.ChoiceField(choices=TeamRole.choices, default=TeamRole.MEMBER)


class TeamMemberUpdateRoleSerializer(serializers.ModelSerializer):
    """Allows changing a member's role (admin/member)."""

    class Meta:
        model = TeamMembership
        fields = ["role"]

    def validate_role(self, value):
        if value == TeamRole.OWNER:
            raise serializers.ValidationError("Cannot set role to 'owner' directly.")
        return value


class TeamListSerializer(serializers.ModelSerializer):
    created_by = UserMinimalSerializer(read_only=True)

    class Meta:
        model = Team
        fields = ["id", "name", "created_by", "created_at"]
        read_only_fields = fields


class TeamDetailSerializer(serializers.ModelSerializer):
    """Detailed info about a single team with member count."""

    created_by = UserMinimalSerializer(read_only=True)
    member_count = serializers.SerializerMethodField()

    class Meta:
        model = Team
        fields = ["id", "name", "created_by", "created_at", "member_count"]
        read_only_fields = fields

    def get_member_count(self, obj):
        return getattr(obj, "member_count", obj.memberships.count())


class TeamCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)


class TeamUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Team
        fields = ["id", "name", "created_at"]
        read_only_fields = ["id", "created_at"]


class TransferOwnershipSerializer(serializers.Serializer):
    new_owner_id = serializers.UUIDField()
