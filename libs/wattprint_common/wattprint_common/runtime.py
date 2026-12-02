"""What the shared code needs from its host service, injected once at startup via configure().

Hosts pass their own settings object (read at call time, so a changed value is seen at once) and
their async session factory. The library never imports a service's Settings or database module.
"""

from typing import Any

settings: Any = None  # needs: trust_gateway_headers, gateway_key, internal_service_key,
# consent_enforced, demo_homes_file, and the *_url fields base_url() reads
session_factory: Any = None  # async_sessionmaker used by outbound.py


def configure(*, settings: Any, session_factory: Any = None) -> None:
    globals().update(settings=settings, session_factory=session_factory)
