import uuid

from django.db import models

from users.models import User


class EntityType(models.TextChoices):
    USER = "user"
    TEAM = "team"
    PROJECT = "project"
    TICKET = "ticket"
    COMMENT = "comment"


class EntityAttachment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    file_id = models.UUIDField(unique=True, db_index=True)
    entity_type = models.CharField(
        max_length=50,
        choices=EntityType.choices,
    )
    entity_id = models.UUIDField(db_index=True)
    uploader = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="uploaded_attachments",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "entity_attachments"
        ordering = ["-created_at"]
        indexes = [
            models.Index(
                fields=["entity_type", "entity_id"],
                name="idx_att_entity",
            ),
        ]

    def __str__(self):
        return f"{self.entity_type}:{self.entity_id} -> {self.file_id}"
