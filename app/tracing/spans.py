from contextlib import contextmanager
from typing import Any, Iterator

import sentry_sdk


@contextmanager
def traced_span(
    op: str,
    name: str,
    data: dict[str, Any] | None = None,
) -> Iterator[Any]:
    """Create a Sentry span when tracing is enabled; otherwise a no-op span."""
    with sentry_sdk.start_span(op=op, name=name) as span:
        for key, value in (data or {}).items():
            try:
                span.set_data(key, value)
            except Exception:
                # Telemetry must never break an incident investigation.
                pass
        yield span
