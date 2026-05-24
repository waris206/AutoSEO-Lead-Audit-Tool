import ipaddress
import re
import socket
from urllib.parse import urlparse, urlunparse


EMAIL_RE = re.compile(r"^[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}$", re.IGNORECASE)


class ValidationError(ValueError):
    """Raised when user-submitted input is unsafe or invalid."""


def validate_email(email: str) -> str:
    cleaned = (email or "").strip()
    if not EMAIL_RE.match(cleaned):
        raise ValidationError("Please enter a valid email address.")
    return cleaned.lower()


def normalize_homepage_url(raw_url: str) -> str:
    return _normalize_public_url(raw_url, homepage_only=True, resolve_dns=False)


def validate_public_http_url(url: str, resolve_dns: bool = True) -> str:
    normalized = normalize_homepage_url(url)
    hostname = urlparse(normalized).hostname
    if resolve_dns and hostname:
        _reject_private_resolved_hosts(hostname)
    return normalized


def validate_public_redirect_url(url: str, resolve_dns: bool = True) -> str:
    normalized = _normalize_public_url(url, homepage_only=False, resolve_dns=False)
    hostname = urlparse(normalized).hostname
    if resolve_dns and hostname:
        _reject_private_resolved_hosts(hostname)
    return normalized


def _normalize_public_url(raw_url: str, homepage_only: bool, resolve_dns: bool) -> str:
    value = (raw_url or "").strip()
    if not value:
        raise ValidationError("Please enter a website URL.")

    if "://" not in value:
        value = f"https://{value}"

    parsed = urlparse(value)
    if parsed.scheme not in {"http", "https"}:
        raise ValidationError("Only public http and https URLs are supported.")
    if not parsed.hostname:
        raise ValidationError("Please enter a complete website URL.")

    hostname = parsed.hostname.strip(".").lower()
    if hostname in {"localhost", "0.0.0.0"} or hostname.endswith(".local"):
        raise ValidationError("Local and private network URLs are not supported.")

    _reject_private_literal_ip(hostname)

    netloc = hostname
    if parsed.port:
        netloc = f"{netloc}:{parsed.port}"

    if resolve_dns and hostname:
        _reject_private_resolved_hosts(hostname)

    path = "/" if homepage_only else parsed.path or "/"
    query = "" if homepage_only else parsed.query
    return urlunparse((parsed.scheme, netloc, path, "", query, ""))


def _reject_private_literal_ip(hostname: str) -> None:
    try:
        ip = ipaddress.ip_address(hostname)
    except ValueError:
        return

    if _is_disallowed_ip(ip):
        raise ValidationError("Local and private network URLs are not supported.")


def _reject_private_resolved_hosts(hostname: str) -> None:
    try:
        infos = socket.getaddrinfo(hostname, None)
    except socket.gaierror as exc:
        raise ValidationError("The website host could not be resolved.") from exc

    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if _is_disallowed_ip(ip):
            raise ValidationError("Local and private network URLs are not supported.")


def _is_disallowed_ip(ip: ipaddress._BaseAddress) -> bool:
    return (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )
