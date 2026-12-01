"""Login rate limit (NFR1, KAN-30): 5 failed attempts per email+IP per minute,
plus 20 per IP across all emails. Counters live in Django's cache.

The default local-memory cache is per process, which is fine for the
single-process demo server; a multi-process deployment needs a shared cache
(e.g. database or Redis cache backend) for the limit to be global.
"""

from django.core.cache import cache

WINDOW_SECONDS = 60
MAX_PER_ACCOUNT = 5
MAX_PER_IP = 20


def _client_ip(request):
    # REMOTE_ADDR only: X-Forwarded-For is client-controlled unless a trusted proxy rewrites it.
    return request.META.get("REMOTE_ADDR", "unknown")


def _keys(request, email):
    ip = _client_ip(request)
    return (f"login-fail:acct:{ip}:{email}", MAX_PER_ACCOUNT), (f"login-fail:ip:{ip}", MAX_PER_IP)


def is_locked(request, email):
    return any((cache.get(key) or 0) >= limit for key, limit in _keys(request, email))


def register_failure(request, email):
    for key, _ in _keys(request, email):
        if not cache.add(key, 1, WINDOW_SECONDS):
            try:
                cache.incr(key)
            except ValueError:  # expired between add and incr
                cache.add(key, 1, WINDOW_SECONDS)


def clear(request, email):
    cache.delete(_keys(request, email)[0][0])
