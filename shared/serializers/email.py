from django.db import models


class ResourceType(models.TextChoices):
    PROJECT = "project"
    TEAM = "team"
