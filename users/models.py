import uuid

from django.core.validators import RegexValidator
from django.db import models

username_validator = RegexValidator(
    regex=r"^[a-zA-Z0-9_.-]+$",
    message="Username can only contain alphanumeric characters, dots, underscores, and hyphens.",
)


class UserRole(models.TextChoices):
    SUPER_ADMIN = "super_admin"
    STANDARD = "standard"


class User(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    email = models.EmailField(unique=True, null=True, blank=True)
    first_name = models.CharField(max_length=128)
    last_name = models.CharField(max_length=128)
    profile_picture = models.ImageField(upload_to="avatars/", null=True, blank=True)
    phone_number = models.CharField(max_length=15, null=False, blank=False)
    username = models.CharField(
        max_length=32,
        unique=True,
        null=True,
        blank=False,
        validators=[username_validator],
        db_index=True,
    )
    discord_id = models.CharField(max_length=32, blank=True, null=True)
    slack_id = models.CharField(max_length=32, blank=True, null=True)

    is_validated = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "users"

    @property
    def is_authenticated(self):
        return True

    def __str__(self):
        return self.email or str(self.id)
