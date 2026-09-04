from rest_framework import serializers

from attachments.models import EntityType
from devboard_issue_tracker.config import settings


class FileUploadRequestSerializer(serializers.Serializer):
    original_filename = serializers.CharField(max_length=255)
    declared_content_type = serializers.CharField(max_length=100)
    entity_type = serializers.ChoiceField(choices=EntityType.choices)
    entity_id = serializers.UUIDField()
    declared_size_bytes = serializers.IntegerField(
        min_value=1,
        max_value=settings.MAX_FILE_SIZE_BYTES,
        help_text="Declared file size in bytes (maximum 5MB allowed)",
    )
    metadata = serializers.DictField(
        child=serializers.CharField(),
        required=False,
        default=dict,
    )


class UploadUrlResponseSerializer(serializers.Serializer):
    file_id = serializers.UUIDField()
    upload_url = serializers.CharField()
    expires_at = serializers.DateTimeField()


class FileDownloadUrlSerializer(serializers.Serializer):
    file_id = serializers.UUIDField()
    download_url = serializers.CharField()
    expires_at = serializers.DateTimeField()


class FileReadSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    original_filename = serializers.CharField(max_length=255)
    detected_content_type = serializers.CharField(
        max_length=100, allow_null=True, required=False
    )
    file_size_bytes = serializers.IntegerField(allow_null=True, required=False)
    status = serializers.ChoiceField(choices=["pending", "completed", "failed"])
    entity_type = serializers.CharField(max_length=50)
    entity_id = serializers.UUIDField()
    uploader_id = serializers.UUIDField()
    metadata = serializers.DictField(default=dict)
    created_at = serializers.DateTimeField()


class FileListResponseSerializer(serializers.Serializer):
    items = FileReadSerializer(many=True)
    total_count = serializers.IntegerField(min_value=0)
    limit = serializers.IntegerField(min_value=1)
    offset = serializers.IntegerField(min_value=0)


class BulkDownloadUrlRequestSerializer(serializers.Serializer):
    file_ids = serializers.ListField(
        child=serializers.UUIDField(),
        allow_empty=False,
        min_length=1,
        max_length=100,
    )
    inline = serializers.BooleanField(default=True)


class DownloadUrlRequestSerializer(serializers.Serializer):
    inline = serializers.BooleanField(
        default=True,
        required=False,
        help_text="If True, preview the file in browser. If False, force attachment download.",
    )


class FileListQuerySerializer(serializers.Serializer):
    entity_type = serializers.ChoiceField(choices=EntityType.choices, required=True)
    entity_id = serializers.UUIDField(required=True)
    uploader_id = serializers.UUIDField(required=False, default=None)
    status = serializers.ChoiceField(
        choices=["pending", "completed", "failed"],
        required=False,
        default="completed",
    )
    limit = serializers.IntegerField(
        min_value=1, max_value=100, default=20, required=False
    )
    offset = serializers.IntegerField(min_value=0, default=0, required=False)
