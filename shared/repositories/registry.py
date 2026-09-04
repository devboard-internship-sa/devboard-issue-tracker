from typing import Dict, Type
from attachments.models import EntityType

REPO_REGISTRY: Dict[str, Type] = {}

def register_repository(entity_type: EntityType):
    def decorator(cls):
        REPO_REGISTRY[entity_type.value] = cls
        return cls
    return decorator