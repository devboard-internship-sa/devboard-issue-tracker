import uuid

from django.db import models
from django.db.models import Q

from projects.models import Project
from users.models import User


class SprintStatus(models.TextChoices):
    PLANNED = "planned", "Planned"
    ACTIVE = "active", "Active"
    COMPLETED = "completed", "Completed"


class Sprint(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="sprints",
    )
    name = models.CharField(max_length=255)
    goal = models.TextField(blank=True, default="")

    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)

    status = models.CharField(
        max_length=20,
        choices=SprintStatus.choices,
        default=SprintStatus.PLANNED,
        db_index=True,
    )

    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_sprints",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "sprints"
        ordering = ["-created_at"]

        constraints = [
            # Only ONE sprint per project may be 'active' at any time
            models.UniqueConstraint(
                fields=["project"],
                condition=Q(status=SprintStatus.ACTIVE, deleted_at__isnull=True),
                name="unique_active_sprint_per_project",
            ),
            models.CheckConstraint(
                condition=(
                    Q(start_date__isnull=True)
                    | Q(end_date__isnull=True)
                    | Q(end_date__gte=models.F("start_date"))
                ),
                name="sprint_end_date_after_start_date",
            ),
        ]
        indexes = [
            models.Index(fields=["project", "status", "deleted_at"]),
        ]

    def __str__(self):
        return f"{self.name} ({self.status})"
