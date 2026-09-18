import uuid
from typing import Any, Dict, List, Tuple

from rest_framework import status
from rest_framework.exceptions import NotFound, PermissionDenied

from attachments.models import EntityType
from attachments.serializers import BulkDownloadUrlRequestSerializer
from devboard_issue_tracker.config import settings
from shared.repositories.attachment_repository import EntityAttachmentRepository
from shared.services.entity_access import AttachmentAction, assert_entity_access
from shared.services.logging import logger
from shared.services.service_client import ServiceClient
from shared.services.service_retry import call_service_with_retry
from users.models import User


class EntityAttachmentService:
    @staticmethod
    async def _cleanup_unauthorized_file(file_id: uuid.UUID):
        """Deletes the remote file if confirmation validation fails."""
        try:
            await call_service_with_retry(
                base_url=settings.DEVBOARD_FILES_URL,
                endpoint=f"/api/files/{file_id}",
                method="DELETE",
                max_retries=3,
            )
        except Exception as e:
            logger.warning(f"Failed to cleanup unauthorized file {file_id}: {e}")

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

        payload = validated_data.copy()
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
    async def confirm_upload(
        user: User, file_id: uuid.UUID
    ) -> Tuple[Dict[str, Any], int]:
        """
        Validates uploader and entity access before confirming upload,
        preventing unauthorized confirmation or file tampering.
        Confirms upload with files microservice, validates security scans,
        links attachment locally and handles avatar replacement.
        """
        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }

        meta_data, meta_status, _ = await ServiceClient.get(
            settings.DEVBOARD_FILES_URL,
            f"/api/files/{file_id}",
            headers=internal_headers,
        )
        if meta_status != status.HTTP_200_OK:
            return meta_data, meta_status

        entity_type = meta_data.get("entity_type")
        entity_id = meta_data.get("entity_id")
        uploader_id = meta_data.get("uploader_id")

        if str(user.id) != str(uploader_id):
            logger.warning(
                f"User {user.id} attempted to confirm file {file_id} owned by {uploader_id}"
            )
            raise PermissionDenied("You can only confirm your own uploads.")

        try:
            await assert_entity_access(
                user=user,
                entity_type=entity_type,
                entity_id=entity_id,
                action=AttachmentAction.UPLOAD,
            )
        except (PermissionDenied, NotFound) as err:
            await EntityAttachmentService._cleanup_unauthorized_file(file_id)
            raise err

        response_data, status_code = await ServiceClient.post(
            settings.DEVBOARD_FILES_URL,
            f"/api/files/{str(file_id)}/confirm",
            data={},
            headers=internal_headers,
        )

        if status_code != status.HTTP_200_OK:
            return response_data, status_code

        # Avatar replacement handling (clean up old avatar if exists)
        if entity_type == EntityType.USER:
            old_avatar = await EntityAttachmentRepository.get_by_entity(
                EntityType.USER, entity_id
            )

            if old_avatar and str(old_avatar.file_id) != str(file_id):
                _, del_status = await call_service_with_retry(
                    base_url=settings.DEVBOARD_FILES_URL,
                    endpoint=f"/api/files/{str(old_avatar.file_id)}",
                    method="DELETE",
                    max_retries=3,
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

    @staticmethod
    async def list_attachments(
        user: User,
        query_params: Dict[str, Any],
    ) -> Tuple[Dict[str, Any], int]:
        """
        Validates read access for the target entity and fetches
        the paginated file list from the Files microservice.
        """
        await assert_entity_access(
            user=user,
            entity_type=query_params["entity_type"],
            entity_id=query_params["entity_id"],
            action=AttachmentAction.READ,
        )

        params = {}
        for k, v in query_params.items():
            if v is not None:
                params[k] = v if isinstance(v, (int, float, bool)) else str(v)

        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        data, status_code, _ = await ServiceClient.get(
            settings.DEVBOARD_FILES_URL,
            "/api/files",
            params=params,
            headers=internal_headers,
        )
        return data, status_code

    @staticmethod
    async def get_file_data(
        user: User, file_id: uuid.UUID
    ) -> Tuple[Dict[str, Any], int]:
        """Validates read access for the target entity and fetches file metadata"""
        file = await EntityAttachmentRepository.get_by_file_id(file_id)
        if not file:
            raise NotFound(f"File with id {file_id} not found.")

        await assert_entity_access(
            user=user,
            entity_type=file.entity_type,
            entity_id=file.entity_id,
            action=AttachmentAction.READ,
        )

        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        data, status_code, _ = await ServiceClient.get(
            settings.DEVBOARD_FILES_URL,
            f"/api/files/{file_id}",
            headers=internal_headers,
        )
        return data, status_code

    @staticmethod
    async def delete_file(
        user: User, file_id: uuid.UUID
    ) -> Tuple[str | Dict[str, Any], int]:
        """
        Validates delete access for the target entity, delete file from MinIO
        and delete local row
        """
        file = await EntityAttachmentRepository.get_by_file_id(file_id)
        if not file:
            raise NotFound(f"File with id {file_id} not found.")

        await assert_entity_access(
            user=user,
            entity_type=file.entity_type,
            entity_id=file.entity_id,
            action=AttachmentAction.DELETE,
        )

        del_data, del_status = await call_service_with_retry(
            base_url=settings.DEVBOARD_FILES_URL,
            endpoint=f"/api/files/{file_id}",
            method="DELETE",
            max_retries=3,
        )

        if del_status in (
            status.HTTP_200_OK,
            status.HTTP_204_NO_CONTENT,
            status.HTTP_404_NOT_FOUND,
        ):
            await EntityAttachmentRepository.delete_by_file_id(file_id)
            return None, status.HTTP_204_NO_CONTENT
        else:
            logger.warning(
                f"Failed to delete file {file_id} from "
                f"files microservice (status: {del_status})"
            )

        return del_data, del_status

    @staticmethod
    async def get_download_url(
        user: User, file_id: uuid.UUID, query_param: Dict[str, Any]
    ) -> Tuple[str | Dict[str, Any], int]:
        """
        Validates read access for the target entity and fetches
        the redirect Location / presigned URL from the files microservice.
        """
        file = await EntityAttachmentRepository.get_by_file_id(file_id)
        if not file:
            raise NotFound(f"File with id {file_id} not found.")

        await assert_entity_access(
            user=user,
            entity_type=file.entity_type,
            entity_id=file.entity_id,
            action=AttachmentAction.READ,
        )

        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        response_data, status_code, headers = await ServiceClient.get(
            settings.DEVBOARD_FILES_URL,
            f"/api/files/{file_id}/download",
            params=query_param,
            headers=internal_headers,
            follow_redirects=False,
        )

        if status_code == status.HTTP_307_TEMPORARY_REDIRECT:
            redirect_url = headers.get("location") or headers.get("Location")
            if not redirect_url:
                return {
                    "detail": "Upstream files service returned a redirect without a Location header."
                }, status.HTTP_502_BAD_GATEWAY
            return redirect_url, status_code

        return response_data, status_code

    @staticmethod
    async def bulk_download_url(
        user: User,
        validated_data: Dict[str, Any],
    ) -> Tuple[List[Dict[str, Any]], int]:
        """
        Resolves each file_id via EntityAttachment, checks READ access,
        and requests presigned download URLs for the authorized subset from the files microservice.
        """
        file_ids = validated_data["file_ids"]
        inline = validated_data.get("inline", True)

        attachments = await EntityAttachmentRepository.filter_by_file_ids(file_ids)
        authorized_file_ids = []

        for file in attachments:
            try:
                await assert_entity_access(
                    user=user,
                    entity_type=file.entity_type,
                    entity_id=file.entity_id,
                    action=AttachmentAction.READ,
                )
                authorized_file_ids.append(str(file.file_id))
            except (NotFound, PermissionDenied):
                continue

        if not authorized_file_ids:
            return [], status.HTTP_200_OK

        payload = BulkDownloadUrlRequestSerializer(
            {"file_ids": authorized_file_ids, "inline": inline}
        )

        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }

        response_data, status_code = await ServiceClient.post(
            settings.DEVBOARD_FILES_URL,
            "/api/files/download-urls",
            data=payload.data,
            headers=internal_headers,
        )
        return response_data, status_code

    @staticmethod
    async def bulk_delete_files(file_ids: List[uuid.UUID | str]) -> bool:
        """
        Deletes files in remote storage first using retries.
        Only drops local EntityAttachment records if remote deletion succeeded.
        """
        if not file_ids:
            return True

        chunk_size = 100
        all_succeeded = True

        for i in range(0, len(file_ids), chunk_size):
            chunk = [str(fid) for fid in file_ids[i : i + chunk_size]]

            cleanup_data, cleanup_status = await call_service_with_retry(
                base_url=settings.DEVBOARD_FILES_URL,
                endpoint="/api/internal/files/bulk-delete",
                method="POST",
                data={"file_ids": chunk},
                max_retries=3,
            )

            if cleanup_status in (status.HTTP_200_OK, status.HTTP_204_NO_CONTENT):
                await EntityAttachmentRepository.delete_attachments_for_file_ids(chunk)
            else:
                all_succeeded = False
                logger.error(
                    f"Remote file deletion failed for chunk [{i}:{i + chunk_size}]. "
                    f"Local EntityAttachment rows retained for reconciliation. Status: {cleanup_status}"
                )

        return all_succeeded
