"""URL extraction from Chinese share snippets, SSRF validation, and platform detection."""
from __future__ import annotations

import ipaddress
import re
import socket
from urllib.parse import urlparse

_URL_RE = re.compile(r"https?://[^\s<>\"'\]\)]+", re.IGNORECASE)

PLATFORM_PATTERNS: list[tuple[str, tuple[str, ...]]] = [
    ("douyin", ("douyin.com", "iesdouyin.com")),
    ("bilibili", ("bilibili.com", "b23.tv")),
    ("xiaohongshu", ("xiaohongshu.com", "xhslink.com")),
    ("youtube", ("youtube.com", "youtu.be")),
    ("tiktok", ("tiktok.com", "vt.tiktok.com")),
    ("xigua", ("ixigua.com",)),
    ("kuaishou", ("kuaishou.com",)),
    ("weibo", ("weibo.com", "weibo.cn")),
]


class UnsafeUrlError(ValueError):
    """Raised when a URL fails scheme or SSRF safety checks."""


def extract_urls(raw_text: str) -> list[str]:
    """Extract candidate HTTP/HTTPS URLs from raw share text (e.g. Douyin/Bilibili mobile share)."""
    matches = _URL_RE.findall(raw_text or "")
    cleaned: list[str] = []
    seen: set[str] = set()
    for url in matches:
        # Strip trailing Chinese/ASCII punctuation often attached in share messages
        url = url.rstrip(".,;:!?，。；：！？、\"'")
        if url and url not in seen:
            seen.add(url)
            cleaned.append(url)
    return cleaned


def detect_platform(url: str) -> str:
    host = (urlparse(url).hostname or "").lower()
    for platform, domains in PLATFORM_PATTERNS:
        if any(host == d or host.endswith("." + d) for d in domains):
            return platform
    return "generic"


def _is_forbidden_ip(ip_str: str) -> bool:
    try:
        ip_obj = ipaddress.ip_address(ip_str)
    except ValueError:
        return False
    return (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
    )


def validate_public_url(url: str, resolve_dns: bool = False) -> str:
    """Validate URL scheme and reject private/loopback/link-local hosts to prevent SSRF."""
    parsed = urlparse(url.strip())
    if parsed.scheme.lower() not in ("http", "https"):
        raise UnsafeUrlError(f"Unsupported URL scheme: {parsed.scheme!r}")
    host = (parsed.hostname or "").strip().lower()
    if not host:
        raise UnsafeUrlError("URL has no hostname")
    if host in ("localhost", "127.0.0.1", "::1", "0.0.0.0") or host.endswith(".local"):
        raise UnsafeUrlError(f"Forbidden internal hostname: {host}")
    if _is_forbidden_ip(host):
        raise UnsafeUrlError(f"Forbidden internal IP address: {host}")

    if resolve_dns:
        try:
            infos = socket.getaddrinfo(host, None)
            for info in infos:
                resolved_ip = info[4][0]
                if _is_forbidden_ip(resolved_ip):
                    raise UnsafeUrlError(f"Hostname resolves to forbidden IP: {resolved_ip}")
        except socket.gaierror:
            pass
    return url.strip()
