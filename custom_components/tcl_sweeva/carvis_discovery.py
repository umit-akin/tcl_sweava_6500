"""Read-only inventory of existing cloud endpoint metadata; no network requests."""
from urllib.parse import urlsplit
import re


def discover(cloud):
    urls = getattr(cloud, "_urls", {}) or {}
    endpoints = {}
    for key, value in urls.items():
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", key):
            continue
        if not isinstance(value, str):
            continue
        try:
            parsed = urlsplit(value if "://" in value else "//" + value)
            host = parsed.hostname
            if host and re.fullmatch(r"[A-Za-z0-9.-]+", host) and (host.endswith(".tcljd.com") or host.endswith(".tcl.com") or host.endswith(".amazonaws.com")):
                endpoints[key] = {"host": host, "scheme": parsed.scheme or None, "port": parsed.port}
        except ValueError:
            continue
    return {"endpoint_keys": sorted(k for k in urls if isinstance(k, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,80}", k)), "endpoints": endpoints, "session_present": {"saas": bool(getattr(cloud, "_saas", None)), "sso": bool(getattr(cloud, "_sso_token", None)), "cognito": bool(getattr(cloud, "_cognito", None)), "aws_iot": getattr(cloud, "_iot", None) is not None}}
