import uuid
from typing import List, Optional

from django.utils import timezone

from attachments.models import EntityAttachment, EntityType
from users.models import User


class EntityAttachmentRepository:
    @staticmethod
    async def get_by_file_id(file_id: str | uuid.UUID) -> Optional[EntityAttachment]:
        """Fetches an attachment record by the files microservice file_id."""
        return await EntityAttachment.objects.filter(file_id=file_id).afirst()

    @staticmethod
    async def get_by_entity(
        entity_type: EntityType | str,
        entity_id: str | uuid.UUID,
    ) -> Optional[EntityAttachment]:
        """Fetches an attachment for a specific entity."""
        return await EntityAttachment.objects.filter(
            entity_type=str(entity_type).lower(),
            entity_id=entity_id,
        ).afirst()

    @staticmethod
    async def create(
        file_id: str | uuid.UUID,
        uploader: User,
        entity_type: EntityType,
        entity_id: str | uuid.UUID,
    ) -> EntityAttachment:
        """Inserts a new attachment mapping in Django Core."""
        return await EntityAttachment.objects.acreate(
            file_id=file_id,
            uploader=uploader,
            entity_type=entity_type,
            entity_id=entity_id,
        )

    @staticmethod
    async def delete_by_file_id(file_id: str | uuid.UUID) -> int:
        """Deletes attachment record by file_id."""
        deleted_count, _ = await EntityAttachment.objects.filter(
            file_id=file_id
        ).adelete()
        return deleted_count

    @staticmethod
    async def filter_by_file_ids(
        file_ids: List[str | uuid.UUID],
    ) -> list[EntityAttachment]:
        """Fetch all attachment records matching a list of file IDs."""
        return [
            file async for file in EntityAttachment.objects.filter(file_id__in=file_ids)
        ]
