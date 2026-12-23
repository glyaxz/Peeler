from .comparator import compare_entries
from .identity import match_credential
from .models import ChangeSet, Credential


def preview_sync(
    apple_entries: tuple[Credential, ...],
    keepass_entries: tuple[Credential, ...],
) -> ChangeSet:
    added: list[Credential] = []
    conflicts: list[str] = []
    matched_keepass: set[str] = set()

    for apple in apple_entries:
        matched = match_credential(apple, keepass_entries)
        if matched is None:
            added.append(apple)
            continue
        matched_keepass.add(matched.id)
        if not compare_entries(apple, matched):
            conflicts.append(matched.id)

    return ChangeSet(
        added_to_keepass=tuple(added),
        changed_in_keepass=tuple(),
        removed_from_keepass=tuple(),
        conflicts=tuple(conflicts),
    )
