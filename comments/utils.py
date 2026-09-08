import re
from typing import Set

MENTION_REGEX = re.compile(r"(?<!\w)@([a-zA-Z0-9_.-]{1,32})")


def extract_usernames(text: str, exclude_username: str | None = None) -> Set[str]:
    """
    Extracts all valid @username mentions from text based on model constraints.
    Deduplicates results and optionally excludes the author's own username
    """
    if not text:
        return set()

    matches = MENTION_REGEX.findall(text)
    usernames: Set[str] = set()

    for match in matches:
        cleaned = match.rstrip(".-").lower()
        if cleaned:
            usernames.add(cleaned)

    if exclude_username:
        usernames.discard(exclude_username.lower())

    return usernames
