from app.adapters.apple.disabled import DisabledAppleAdapter


def test_apple_adapter_reports_no_writes() -> None:
    capabilities = DisabledAppleAdapter().get_capabilities()
    assert not capabilities.read_supported
    assert not capabilities.create_supported
    assert not capabilities.update_supported
    assert not capabilities.delete_supported
