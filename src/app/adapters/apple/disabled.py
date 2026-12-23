from app.adapters.base import AppleAdapter
from app.core.models import AdapterCapabilities, Credential


class DisabledAppleAdapter(AppleAdapter):
    def get_capabilities(self) -> AdapterCapabilities:
        return AdapterCapabilities(
            read_supported=False,
            create_supported=False,
            update_supported=False,
            delete_supported=False,
            incremental_sync_supported=False,
            headless_supported=False,
        )

    def fetch_entries(self) -> tuple[Credential, ...]:
        raise RuntimeError(
            "Apple adapter is disabled; no Apple write or read implementation is active"
        )

    def health_check(self) -> dict[str, str]:
        return {
            "status": "disabled",
            "reason": "Apple write/read adapter not live-proven",
        }
