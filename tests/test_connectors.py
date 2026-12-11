import pytest
from robotledger.connectors import UnsafeSourceURL, _parse_public_url


def test_rejects_non_https_and_credentials(monkeypatch):
    with pytest.raises(UnsafeSourceURL):
        _parse_public_url("http://example.com/data")
    with pytest.raises(UnsafeSourceURL):
        _parse_public_url("https://user:secret@example.com/data")


def test_rejects_non_default_port(monkeypatch):
    with pytest.raises(UnsafeSourceURL):
        _parse_public_url("https://example.com:8443/terms")


def test_rejects_private_dns_resolution(monkeypatch):
    monkeypatch.setattr(
        "socket.getaddrinfo", lambda *args, **kwargs: [(None, None, None, None, ("127.0.0.1", 443))]
    )
    with pytest.raises(UnsafeSourceURL, match="non-public"):
        _parse_public_url("https://example.com/terms")


def test_dns_is_pinned_to_validated_address(monkeypatch):
    monkeypatch.setattr(
        "socket.getaddrinfo", lambda *args, **kwargs: [(None, None, None, None, ("8.8.8.8", 443))]
    )
    host, ip, path = _parse_public_url("https://example.com/terms?scope=data")
    assert (host, ip, path) == ("example.com", "8.8.8.8", "/terms?scope=data")
