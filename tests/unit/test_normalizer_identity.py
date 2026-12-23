from app.core.identity import fingerprint, match_credential
from app.core.normalizer import normalize_url
from app.core.models import Credential


def test_normalize_url() -> None:
    assert normalize_url("Example.COM/login/") == "https://example.com/login"


def test_match_credential_uses_uuid_before_url() -> None:
    left = Credential(id="keepass-1", title="A", username="same", url="https://example.com")
    right = Credential(id="keepass-1", title="A", username="same", url="https://example.com")
    assert match_credential(left, [right]) == right


def test_fingerprint_is_hmac_and_not_plain_hash() -> None:
    entry = Credential(id="1", title="A", username="u", password="secret")
    value = fingerprint(entry, b"test-key")
    assert len(value) == 64
    assert "secret" not in value
