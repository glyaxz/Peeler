import hashlib
import hmac
from collections.abc import Iterable

from .models import Credential
from .normalizer import normalize_url


def stable_match_key(entry: Credential) -> str:
    return f"apple:{entry.id}" if entry.id.startswith("apple:") else f"keepass:{entry.id}"


def match_credential(entry: Credential, candidates: Iterable[Credential]) -> Credential | None:
    for candidate in candidates:
        if entry.id and entry.id == candidate.id:
            return candidate
    url = normalize_url(entry.url)
    if url:
        matches = [
            candidate
            for candidate in candidates
            if normalize_url(candidate.url) == url
            and entry.username
            and entry.username == candidate.username
        ]
        if len(matches) == 1:
            return matches[0]
    return None


def fingerprint(entry: Credential, key: bytes) -> str:
    payload = "\n".join(
        (
            entry.id,
            entry.title,
            entry.username,
            entry.password,
            normalize_url(entry.url),
            entry.notes,
            entry.totp,
            "\n".join(f"{name}={value}" for name, value in sorted(entry.custom_fields.items())),
        )
    ).encode("utf-8")
    return hmac.new(key, payload, hashlib.sha256).hexdigest()
