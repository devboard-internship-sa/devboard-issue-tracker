from django.apps import AppConfig


class SharedConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "shared"

    def ready(self):
        import shared.repositories.comment_repository  # noqa: F401
        import shared.repositories.project_repository  # noqa: F401
        import shared.repositories.team_repository  # noqa: F401
        import shared.repositories.ticket_repository  # noqa: F401
        import shared.repositories.user_repository  # noqa: F401
