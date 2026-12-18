import logging

import sentry_sdk

from app.config import settings

logger = logging.getLogger(__name__)


def initialize_sentry() -> None:
    if not settings.sentry_dsn:
        logger.info("Sentry DSN is empty; telemetry disabled.")
        return

    integrations = []
    try:
        from sentry_sdk.integrations.langchain import LangchainIntegration
        integrations.append(LangchainIntegration())
    except Exception as exc:
        # Sentry's integration may decline activation if LangChain is not installed.
        # The application can still emit its own custom spans.
        logger.warning("LangChain auto-instrumentation unavailable: %s", exc)

    sentry_sdk.init(
        dsn=settings.sentry_dsn,
        environment=settings.sentry_environment,
        release=f"netops-intelligence@{settings.app_version}",
        traces_sample_rate=settings.sentry_traces_sample_rate,
        send_default_pii=settings.sentry_send_default_pii,
        integrations=integrations,
    )
    logger.info("Sentry initialized.")
