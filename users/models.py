import uuid

from django.db import models

class UserRole(models.TextChoices):
    SUPER_ADMIN = "super_admin"
    STANDARD = "standard"

class User(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    email = models.EmailField(unique=True, null=True, blank=True)
    first_name = models.CharField(max_length=128)
    last_name = models.CharField(max_length=128)
    profile_picture = models.ImageField(upload_to="avatars/", null=True, blank=True)
    phone_number = models.CharField(
        max_length=15, null=False, blank=False
    )  
    is_validated = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "users"

    @property
    def is_authenticated(self):
        return True

    def __str__(self):
        return self.email or str(self.id)
