from .models import Credential


def compare_entries(left: Credential, right: Credential) -> bool:
    return (
        left.title == right.title
        and left.username == right.username
        and left.password == right.password
        and left.url == right.url
        and left.notes == right.notes
        and left.totp == right.totp
        and left.custom_fields == right.custom_fields
        and left.group == right.group
    )
