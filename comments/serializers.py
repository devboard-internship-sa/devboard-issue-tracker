from rest_framework import serializers

from comments.models import Comment
from users.serializers import UserMinimalSerializer


class CommentCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Comment
        fields = ["content"]

        extra_kwargs = {
            "content": {
                "required": True,
                "allow_blank": False,
                "trim_whitespace": True,
            },
        }


class CommentListSerializer(serializers.ModelSerializer):
    author = UserMinimalSerializer(read_only=True)

    class Meta:
        model = Comment
        fields = [
            "id",
            "ticket_id",
            "author",
            "content",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields
