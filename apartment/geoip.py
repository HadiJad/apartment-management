"""
Offline IP geolocation helpers.

The project must work with no internet connection at all, so country
detection never contacts an external service.  Iran's IPv4/IPv6 ranges are
bundled in ``apartment/data/iran_ip_ranges.txt`` and loaded once at runtime.

Only one question is answered here: "does this client IP belong to Iran?".
Everything else (language choice, middleware, ...) is built on top of it.
"""

from __future__ import annotations

import bisect
import ipaddress
from functools import lru_cache
from pathlib import Path

from django.conf import settings


DATA_FILE = Path(__file__).resolve().parent / 'data' / 'iran_ip_ranges.txt'


def _merge_ranges(ranges):
    """Merge overlapping/adjacent (start, end) integer ranges."""
    if not ranges:
        return ()
    ranges.sort()
    merged = []
    start, end = ranges[0]
    for next_start, next_end in ranges[1:]:
        if next_start <= end + 1:
            if next_end > end:
                end = next_end
            continue
        merged.append((start, end))
        start, end = next_start, next_end
    merged.append((start, end))
    return tuple(merged)


class _RangeTable:
    """Fast membership test for a merged list of integer ranges."""

    __slots__ = ('starts', 'ends')

    def __init__(self, ranges):
        self.starts = tuple(start for start, _end in ranges)
        self.ends = tuple(end for _start, end in ranges)

    def __bool__(self):
        return bool(self.starts)

    def contains(self, value):
        index = bisect.bisect_right(self.starts, value) - 1
        return index >= 0 and value <= self.ends[index]


@lru_cache(maxsize=1)
def _tables():
    """
    Load and parse the bundled ranges.

    Returns ``(None, None)`` when the data file cannot be read, so callers can
    fall back to the project default language instead of guessing.
    """
    ipv4 = []
    ipv6 = []
    try:
        with DATA_FILE.open(encoding='utf-8') as handle:
            for raw_line in handle:
                line = raw_line.split('#', 1)[0].strip()
                if not line:
                    continue
                try:
                    network = ipaddress.ip_network(line, strict=False)
                except ValueError:
                    continue
                bucket = ipv4 if network.version == 4 else ipv6
                bucket.append(
                    (int(network.network_address), int(network.broadcast_address))
                )
    except OSError:
        return None, None

    return (
        _RangeTable(_merge_ranges(ipv4)),
        _RangeTable(_merge_ranges(ipv6)),
    )


def _normalize_address(value):
    """Return an ipaddress object for ``value`` (or ``None``)."""
    if value is None:
        return None
    if isinstance(value, (ipaddress.IPv4Address, ipaddress.IPv6Address)):
        address = value
    else:
        text = str(value).strip()
        if not text:
            return None
        # Tolerate "1.2.3.4:5678" and "[2001:db8::1]:443" style values.
        if text.startswith('[') and ']' in text:
            text = text[1:text.index(']')]
        elif text.count(':') == 1 and '.' in text:
            text = text.split(':', 1)[0]
        try:
            address = ipaddress.ip_address(text)
        except ValueError:
            return None
    if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped:
        address = address.ipv4_mapped
    return address


def is_iran_ip(value):
    """
    Return ``True`` when ``value`` is inside one of Iran's IP ranges.

    When the bundled data is missing or unreadable the function returns
    ``True``; this keeps the project's Persian default in offline or damaged
    installations instead of accidentally switching everyone to English.
    """
    address = _normalize_address(value)
    if address is None:
        return True

    ipv4_table, ipv6_table = _tables()
    if ipv4_table is None or ipv6_table is None:
        return True

    table = ipv4_table if address.version == 4 else ipv6_table
    return table.contains(int(address))


def is_local_ip(value):
    """Return True for loopback/private/link-local/reserved addresses."""
    address = _normalize_address(value)
    if address is None:
        return True
    return bool(
        address.is_private
        or address.is_loopback
        or address.is_link_local
        or address.is_multicast
        or address.is_reserved
        or address.is_unspecified
    )


def get_client_ip(request):
    """Extract the original client IP, honouring common reverse-proxy headers."""
    meta = request.META

    forwarded = (meta.get('HTTP_X_FORWARDED_FOR') or '').strip()
    if forwarded and getattr(settings, 'GEO_LANGUAGE_TRUST_X_FORWARDED_FOR', True):
        # The left-most entry is the original client.
        return forwarded.split(',', 1)[0].strip()

    real_ip = (meta.get('HTTP_X_REAL_IP') or '').strip()
    if real_ip and getattr(settings, 'GEO_LANGUAGE_TRUST_X_FORWARDED_FOR', True):
        return real_ip

    return (meta.get('REMOTE_ADDR') or '').strip()


def is_iranian_request(request):
    """
    Decide whether the request comes from Iran.

    Local, private and loopback addresses are treated as Iranian so that an
    offline LAN/localhost installation keeps the Persian default language.
    """
    client_ip = get_client_ip(request)
    if not client_ip:
        return True
    if is_local_ip(client_ip):
        return True
    return is_iran_ip(client_ip)
