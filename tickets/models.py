import uuid

from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from labels.models import Label
from projects.models import Project
from sprints.models import Sprint
from users.models import User


class TicketType(models.TextChoices):
    EPIC = "epic", "Epic"
    STORY = "story", "Story"
    TASK = "task", "Task"
    BUG = "bug", "Bug"
    SUBTASK = "subtask", "Subtask"


class TicketStatus(models.TextChoices):
    TO_DO = "to_do", "To Do"
    IN_PROGRESS = "in_progress", "In Progress"
    DONE = "done", "Done"


class TicketPriority(models.TextChoices):
    LOW = "low", "Low"
    MEDIUM = "medium", "Medium"
    HIGH = "high", "High"
    URGENT = "urgent", "Urgent"


class Ticket(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="tickets",
    )

    number = models.PositiveIntegerField(editable=False)

    type = models.CharField(
        max_length=20,
        choices=TicketType.choices,
        default=TicketType.TASK,
        db_index=True,
    )

    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, default="")

    status = models.CharField(
        max_length=20,
        choices=TicketStatus.choices,
        default=TicketStatus.TO_DO,
        db_index=True,
    )

    priority = models.CharField(
        max_length=20,
        choices=TicketPriority.choices,
        default=TicketPriority.MEDIUM,
        db_index=True,
    )

    story_points = models.PositiveSmallIntegerField(null=True, blank=True)

    sprint = models.ForeignKey(
        Sprint,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tickets",
    )

    labels = models.ManyToManyField(
        Label,
        related_name="tickets",
        blank=True,
        db_table="ticket_labels",
    )

    assignee = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_tickets",
    )

    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_tickets",
    )

    parent = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="children",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "tickets"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["project", "number"],
                name="unique_project_ticket_number",
            ),
        ]
        indexes = [
            models.Index(fields=["project", "number"]),
            models.Index(fields=["project", "status", "deleted_at"]),
            models.Index(fields=["sprint", "status", "deleted_at"]),
            models.Index(fields=["assignee", "deleted_at"]),
        ]

    def clean(self):
        super().clean()

        # Closed status timestamp automation
        if self.status == TicketStatus.DONE and not self.closed_at:
            self.closed_at = timezone.now()
        elif self.status != TicketStatus.DONE:
            self.closed_at = None

        # Subtask specific rules: A subtask MUST have a parent
        if self.type == TicketType.SUBTASK and not self.parent:
            raise ValidationError(
                {"parent": "Subtasks must be attached to a parent ticket."}
            )

        # Hierarchy rules when a parent is assigned
        if self.parent:
            # Cross-project parent prevention
            if self.parent.project_id != self.project_id:
                raise ValidationError(
                    {"parent": "Parent ticket must belong to the same project."}
                )

            # Prevent self-referencing loop
            if self.pk and self.parent_id == self.pk:
                raise ValidationError({"parent": "A ticket cannot be its own parent."})

            # Epics cannot have parents
            if self.type == TicketType.EPIC:
                raise ValidationError(
                    {"parent": "An Epic cannot have a parent ticket."}
                )

            # Subtasks can only belong to Story, Task, or Bug
            elif self.type == TicketType.SUBTASK:
                if self.parent.type not in [
                    TicketType.STORY,
                    TicketType.TASK,
                    TicketType.BUG,
                ]:
                    raise ValidationError(
                        {
                            "parent": "Subtasks can only be assigned to a Story, Task, or Bug."
                        }
                    )

            # Stories, Tasks, and Bugs can ONLY have an Epic as a parent (or None)
            elif self.type in [TicketType.STORY, TicketType.TASK, TicketType.BUG]:
                if self.parent.type != TicketType.EPIC:
                    raise ValidationError(
                        {
                            "parent": "Stories, Tasks, and Bugs can only have an Epic as a parent."
                        }
                    )

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.project.key}-{self.number}: {self.title}"
