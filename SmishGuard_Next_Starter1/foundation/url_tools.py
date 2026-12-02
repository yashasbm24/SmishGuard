"""Static URL inspection. No target requests, DNS lookup or suffix-list download."""
import ipaddress
import re
from urllib.parse import urlsplit
import tldextract

SUFFIXES = tldextract.TLDExtract(suffix_list_urls=(), cache_dir=None)
URL_PATTERN = re.compile(
    r"https?://[^\s<>]+|(?<![\w@.-])www\.[^\s<>]+|"
    r"(?<![\w@.-])(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,63}(?:[/?#][^\s<>]*)?", re.I)
TLD_FLAGS = {"xyz", "top", "live", "site", "online", "ru", "cn", "vip", "club", "buzz", "work"}
BRANDS = {"usps": {"usps.com"}, "paypal": {"paypal.com"}, "chase": {"chase.com"},
          "apple": {"apple.com"}, "netflix": {"netflix.com"}, "fedex": {"fedex.com"}}


def is_likely_bare_url(value):
    """Conservative offline filter for dotted prose without an explicit scheme.

    The bundled public-suffix snapshot requires both a domain and known suffix.
    Honorific.Name is treated as prose unless it has a path/query or www prefix.
    Explicit HTTP links bypass this filter so unknown destinations remain evidence.
    """
    try:
        parsed = urlsplit("http://" + value)
        host = (parsed.hostname or "").rstrip(".")
        ext = SUFFIXES(host)
        if not ext.domain or not ext.suffix:
            return False
        labels = host.split(".")
        if (len(labels) == 2 and labels[0].lower() in
                {"mr", "mrs", "ms", "miss", "dr", "prof", "sr", "jr", "rev", "st"}
                and not parsed.path and not parsed.query and not parsed.fragment):
            return False
        if (len(labels) == 2 and len(labels[0]) == 1 and labels[0].isupper()
                and len(labels[1]) >= 3 and labels[1].istitle()
                and not parsed.path and not parsed.query and not parsed.fragment):
            return False
        return True
    except (ValueError, UnicodeError):
        return False


def extract_urls(text):
    found = []
    for value in URL_PATTERN.findall(text or ""):
        value = value.rstrip(".,!?;:)\"'")
        if not value.lower().startswith(("http://", "https://")):
            if not is_likely_bare_url(value):
                continue
            value = "http://" + value
        if value not in found:
            found.append(value)
    return found


def validate_submission_url(url):
    """Preliminary syntax and public-literal checks, not a website safety verdict."""
    try:
        if not isinstance(url, str) or not url or len(url) > 2048 or any(c.isspace() for c in url):
            raise ValueError("Invalid URL length or whitespace")
        p = urlsplit(url)
        if p.scheme.lower() not in ("http", "https") or not p.hostname:
            raise ValueError("Only HTTP/HTTPS URLs with a hostname are supported")
        if p.username is not None or p.password is not None:
            raise ValueError("Embedded credentials are not allowed")
        if p.port not in (None, 80, 443):
            raise ValueError("Only standard web ports are supported")
        host = p.hostname.lower().rstrip(".")
        if host == "localhost" or host.endswith((".localhost", ".local", ".internal", ".invalid", ".test")):
            raise ValueError("Local or reserved demo hostnames cannot be submitted")
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            if "." not in host or not SUFFIXES(host).suffix:
                raise ValueError("A hostname with a recognized public suffix is required")
        else:
            if not address.is_global:
                raise ValueError("Non-public IP addresses are blocked")
        return {"allowed": True, "reason": "Preliminary checks passed"}
    except (ValueError, TypeError, UnicodeError) as exc:
        return {"allowed": False, "reason": str(exc)}


def inspect_url(url):
    try:
        p = urlsplit(url)
        host = (p.hostname or "").lower().rstrip(".")
        ext = SUFFIXES(host)
        domain = ext.top_domain_under_public_suffix or host
        flags = []
        if ext.suffix in TLD_FLAGS:
            flags.append(f"Selected higher-risk TLD indicator: .{ext.suffix}")
        hostname_tokens = set(re.split(r"[.-]+", host))
        for brand, official in BRANDS.items():
            if brand in hostname_tokens and domain not in official:
                flags.append(f"Possible {brand} impersonation outside its listed domain")
        return {"url": url, "hostname": host, "registered_domain": domain,
                "subdomain": ext.subdomain, "flags": flags,
                "indicator_level": "high" if len(flags) >= 2 else "medium" if flags else "low",
                "note": "Heuristic indicators do not establish whether a page is safe."}
    except (ValueError, UnicodeError):
        return {"url": url, "flags": ["Malformed URL"], "indicator_level": "unknown"}
