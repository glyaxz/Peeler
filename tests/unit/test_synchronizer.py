from app.core.models import Credential
from app.core.synchronizer import preview_sync


def test_preview_finds_new_apple_entry() -> None:
    apple = Credential(id="apple:1", title="New", username="u", password="p")
    result = preview_sync((apple,), ())
    assert result.added_to_keepass == (apple,)


def test_preview_finds_conflict() -> None:
    apple = Credential(id="apple:1", title="A", username="u", password="apple")
    keepass = Credential(id="apple:1", title="A", username="u", password="keepass")
    result = preview_sync((apple,), (keepass,))
    assert result.conflicts == ("apple:1",)


def test_preview_does_not_propagate_deletion_without_tombstone() -> None:
    keepass = Credential(id="keepass:1", title="A")
    result = preview_sync((), (keepass,))
    assert result.removed_from_keepass == ()
