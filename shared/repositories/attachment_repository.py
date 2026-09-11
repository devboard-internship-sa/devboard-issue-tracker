import uuid
from typing import List, Optional

from django.contrib.postgres.aggregates import ArrayAgg
from django.contrib.postgres.fields import ArrayField
from django.db.models import OuterRef, Subquery, UUIDField, Value
from django.db.models.functions import Coalesce

from attachments.models import EntityAttachment, EntityType
from users.models import User


def with_entity_attachments(queryset, entity_type: EntityType | str):
    """Subquery that aggregates all file_id UUIDs for each entity into an array."""
    attachments_subquery = (
        EntityAttachment.objects.filter(
            entity_type=entity_type,
            entity_id=OuterRef("pk"),
        )
        .values("entity_id")
        .annotate(file_ids=ArrayAgg("file_id"))
        .values("file_ids")
    )
    return queryset.annotate(
        file_ids=Coalesce(
            Subquery(attachments_subquery),
            Value([], output_field=ArrayField(UUIDField())),
        )
    )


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

    @staticmethod
    def get_file_ids_for_entities(
        entity_type: EntityType | str, entity_ids: List[uuid.UUID | str]
    ) -> List[str]:
        """Fetches file_ids for a given entity type without deleting records."""
        if not entity_ids:
            return []
        return list(
            EntityAttachment.objects.filter(
                entity_type=str(entity_type).lower(), entity_id__in=entity_ids
            ).values_list("file_id", flat=True)
        )

    @staticmethod
    def get_file_ids_for_entity_map(
        entity_map: dict[EntityType, List[uuid.UUID | str]],
    ) -> List[str]:
        """Fetches file_ids across multiple entity types without deleting records."""
        all_file_ids = []
        for entity_type, entity_ids in entity_map.items():
            if entity_ids:
                all_file_ids.extend(
                    EntityAttachmentRepository.get_file_ids_for_entities(
                        entity_type, entity_ids
                    )
                )
        return [str(fid) for fid in all_file_ids]

    @staticmethod
    async def delete_attachments_for_file_ids(file_ids: List[str | uuid.UUID]) -> int:
        """Deletes local EntityAttachment rows for the specified file IDs."""
        if not file_ids:
            return 0
        deleted_count, _ = await EntityAttachment.objects.filter(
            file_id__in=file_ids
        ).adelete()
        return deleted_count
