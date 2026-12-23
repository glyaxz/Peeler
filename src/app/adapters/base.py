from abc import ABC, abstractmethod

from app.core.models import AdapterCapabilities, Credential


class AppleAdapter(ABC):
    @abstractmethod
    def get_capabilities(self) -> AdapterCapabilities: ...

    @abstractmethod
    def fetch_entries(self) -> tuple[Credential, ...]: ...

    def health_check(self) -> dict[str, str]:
        return {"status": "disabled"}


class KeepassAdapter(ABC):
    @abstractmethod
    def unlock(self) -> None: ...

    @abstractmethod
    def lock(self) -> None: ...

    @abstractmethod
    def fetch_entries(self) -> tuple[Credential, ...]: ...

    @abstractmethod
    def get_entry(self, entry_id: str) -> Credential | None: ...

    @abstractmethod
    def create_entry(self, entry: Credential) -> Credential: ...

    @abstractmethod
    def update_entry(self, entry_id: str, entry: Credential) -> Credential: ...

    @abstractmethod
    def delete_entry(self, entry_id: str) -> None: ...

    @abstractmethod
    def backup(self) -> str: ...

    @abstractmethod
    def health_check(self) -> dict[str, str]: ...
