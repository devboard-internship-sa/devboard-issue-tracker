import uuid

from django.core.validators import RegexValidator
from django.db import models
from django.db.models.functions import Lower

from projects.models import Project

hex_color_validator = RegexValidator(
    regex=r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$",
    message="Color must be a valid hex code (e.g. #FF5733 or #FFF).",
)


class Label(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="labels",
    )

    name = models.CharField(max_length=50)
    color = models.CharField(
        max_length=9,
        validators=[hex_color_validator],
        default="#6B7280",
    )

    class Meta:
        db_table = "labels"
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                Lower("name"),
                models.F("project"),
                name="unique_project_label_name_ci",
            )
        ]
        indexes = [
            models.Index(fields=["project", "name"]),
        ]

    def __str__(self):
        return self.name
