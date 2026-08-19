import uuid

from django.db import models

from teams.models import Team
from users.models import User


class ProjectRole(models.TextChoices):
    OWNER = "owner", "Owner"
    PROJECT_ADMIN = "project_admin", "Project Admin"
    CONTRIBUTOR = "contributor", "Contributor"
    VIEWER = "viewer", "Viewer "


class Project(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    team = models.ForeignKey(
        Team,
        on_delete=models.CASCADE,
        related_name="projects",
    )
    name = models.CharField(max_length=255)
    key = models.CharField(max_length=10)  # e.g. "DEV", "PROJ"
    description = models.TextField(null=True, blank=True)

    ticket_counter = models.PositiveIntegerField(default=0)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_projects",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "projects"
        constraints = [
            models.UniqueConstraint(
                fields=["team", "key"],
                condition=models.Q(deleted_at__isnull=True),
                name="unique_active_team_project_key",
            )
        ]

    def __str__(self):
        return f"{self.name} ({self.key})"


class ProjectMembership(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="memberships",
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="project_memberships",
    )

    role = models.CharField(
        max_length=20,
        choices=ProjectRole.choices,
        default=ProjectRole.CONTRIBUTOR,
    )
    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "project_memberships"
        unique_together = ("project", "user")

    def __str__(self):
        return f"{self.user.email} - {self.role} in {self.project.name}"
