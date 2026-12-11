"""Bounded HTTPS fetcher for untrusted public source documents.

Connections are pinned to a validated public IP while TLS SNI and certificate
verification remain bound to the requested host. Redirects are revalidated.
"""

from __future__ import annotations

import http.client
import ipaddress
import socket
import ssl
from dataclasses import dataclass
from urllib.parse import urljoin, urlsplit


class UnsafeSourceURL(ValueError):
    pass


class PinnedHTTPSConnection(http.client.HTTPSConnection):
    def __init__(self, host: str, pinned_ip: str, **kwargs):
        super().__init__(host, **kwargs)
        self.pinned_ip = pinned_ip

    def connect(self):
        raw = socket.create_connection(
            (self.pinned_ip, self.port), self.timeout, self.source_address
        )
        if self._tunnel_host:
            self.sock = raw
            self._tunnel()
        self.sock = self._context.wrap_socket(raw, server_hostname=self.host)


@dataclass(frozen=True)
class SourceObservation:
    requested_url: str
    final_url: str
    status: int
    content_type: str | None
    body: bytes
    sha256: str
    redirects: tuple[str, ...] = ()


def _resolve_public(host: str, port: int) -> str:
    try:
        answers = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise UnsafeSourceURL(f"Could not resolve host: {host}") from exc
    addresses = {item[4][0] for item in answers}
    if not addresses:
        raise UnsafeSourceURL(f"No addresses resolved for host: {host}")
    parsed = [ipaddress.ip_address(address.split("%", 1)[0]) for address in addresses]
    if any(not address.is_global for address in parsed):
        raise UnsafeSourceURL("Source host resolves to a non-public network address")
    # The connection uses this exact validated IP, preventing a second DNS lookup.
    return min(addresses, key=lambda value: (":" in value, value))


def _parse_public_url(url: str) -> tuple[str, str, str]:
    parts = urlsplit(url)
    if parts.scheme != "https" or not parts.hostname or parts.username or parts.password:
        raise UnsafeSourceURL("Only credential-free HTTPS URLs are supported")
    if parts.port not in (None, 443):
        raise UnsafeSourceURL("Only the default HTTPS port is supported")
    host = parts.hostname.rstrip(".").encode("idna").decode("ascii").lower()
    ip = _resolve_public(host, 443)
    path = parts.path or "/"
    if parts.query:
        path += "?" + parts.query
    return host, ip, path


def fetch_public_source(
    url: str, *, max_bytes: int = 2_000_000, max_redirects: int = 3, timeout: float = 8.0
) -> SourceObservation:
    """Fetch a public source document with DNS pinning, redirect checks and size caps."""
    if max_bytes < 1 or max_redirects < 0:
        raise ValueError("max_bytes must be positive and max_redirects non-negative")
    requested = url
    redirects: list[str] = []
    context = ssl.create_default_context()
    for hop in range(max_redirects + 1):
        host, ip, path = _parse_public_url(url)
        conn = PinnedHTTPSConnection(host, ip, timeout=timeout, context=context)
        try:
            conn.request(
                "GET",
                path,
                headers={
                    "User-Agent": "RobotLedger/0.1 (source evidence fetch)",
                    "Accept": "text/html,application/json,text/plain,application/pdf,*/*",
                },
            )
            response = conn.getresponse()
            if response.status in {301, 302, 303, 307, 308}:
                location = response.getheader("Location")
                if not location or hop >= max_redirects:
                    raise UnsafeSourceURL("Redirect limit reached or redirect target missing")
                url = urljoin(url, location)
                redirects.append(url)
                continue
            declared = response.getheader("Content-Length")
            if declared and int(declared) > max_bytes:
                raise UnsafeSourceURL(f"Response exceeds {max_bytes} byte limit")
            chunks = bytearray()
            while len(chunks) <= max_bytes:
                chunk = response.read(min(64 * 1024, max_bytes + 1 - len(chunks)))
                if not chunk:
                    break
                chunks.extend(chunk)
            if len(chunks) > max_bytes:
                raise UnsafeSourceURL(f"Response exceeds {max_bytes} byte limit")
            import hashlib

            return SourceObservation(
                requested,
                url,
                response.status,
                response.getheader("Content-Type"),
                bytes(chunks),
                hashlib.sha256(chunks).hexdigest(),
                tuple(redirects),
            )
        finally:
            conn.close()
    raise UnsafeSourceURL("Redirect limit reached")
