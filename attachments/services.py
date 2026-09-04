import uuid
from typing import Any, Dict, Tuple

from rest_framework import status
from rest_framework.exceptions import PermissionDenied

from attachments.models import EntityType
from devboard_issue_tracker.config import settings
from shared.repositories.attachment_repository import EntityAttachmentRepository
from shared.services.entity_access import AttachmentAction, assert_entity_access
from shared.services.logging import logger
from shared.services.service_client import ServiceClient
from users.models import User


class EntityAttachmentService:
    @staticmethod
    async def request_upload_url(
        user,
        validated_data: Dict[str, Any],
    ) -> Tuple[Dict[str, Any], int]:
        """
        Validates entity permissions and requests a presigned PUT URL
        from the files microservice.
        """
        await assert_entity_access(
            user=user,
            entity_type=validated_data["entity_type"],
            entity_id=validated_data["entity_id"],
            action=AttachmentAction.UPLOAD,
        )

        payload = validated_data
        payload["entity_id"] = str(payload["entity_id"])
        payload["entity_type"] = str(payload["entity_type"])
        payload["uploader_id"] = str(user.id)

        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        response_data, status_code = await ServiceClient.post(
            settings.DEVBOARD_FILES_URL,
            "/api/files/upload-url",
            data=payload,
            headers=internal_headers,
        )
        return response_data, status_code

    @staticmethod
    async def confirm_upload(user: User, file_id: uuid.UUID):
        """
        Confirms upload with files microservice, validates security scans,
        links attachment locally and handles avatar replacement.
        """
        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        response_data, status_code = await ServiceClient.post(
            settings.DEVBOARD_FILES_URL,
            f"/api/files/{str(file_id)}/confirm",
            data={},
            headers=internal_headers,
        )

        if status_code != status.HTTP_200_OK:
            return response_data, status_code

        entity_type = response_data.get("entity_type")
        entity_id = response_data.get("entity_id")
        uploader_id = response_data.get("uploader_id")

        if str(user.id) != str(uploader_id):
            raise PermissionDenied("You can only confirm your own uploads.")

        # Avatar replacement handling (clean up old avatar if exists)
        if entity_type == EntityType.USER:
            old_avatar = await EntityAttachmentRepository.get_by_entity(
                EntityType.USER, entity_id
            )

            if old_avatar and str(old_avatar.file_id) != str(file_id):
                _, del_status = await ServiceClient.delete(
                    settings.DEVBOARD_FILES_URL,
                    f"/api/files/{str(old_avatar.file_id)}",
                    headers=internal_headers,
                )

                if del_status in (
                    status.HTTP_200_OK,
                    status.HTTP_204_NO_CONTENT,
                    status.HTTP_404_NOT_FOUND,
                ):
                    await EntityAttachmentRepository.delete_by_file_id(
                        old_avatar.file_id
                    )
                else:
                    logger.warning(
                        f"Failed to delete old avatar {old_avatar.file_id} from "
                        f"files microservice (status: {del_status})"
                    )

        existing = await EntityAttachmentRepository.get_by_file_id(file_id)
        if not existing:
            await EntityAttachmentRepository.create(
                file_id=file_id,
                uploader=user,
                entity_type=entity_type,
                entity_id=entity_id,
            )

        return response_data, status_code
