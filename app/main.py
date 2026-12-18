import logging
from contextlib import asynccontextmanager
import sentry_sdk
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.config import settings
from app.tracing.sentry_config import initialize_sentry

logging.basicConfig(level=logging.INFO)
initialize_sentry()

from app.data_access import load_network_data

@asynccontextmanager
async def lifespan(app: FastAPI):
    logging.getLogger(__name__).info("%s starting", settings.app_name)
    yield
    logging.getLogger(__name__).info("%s stopping", settings.app_name)

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Local-first telecom incident investigation agent using synthetic demo data.",
    lifespan=lifespan,
)

class InvestigationRequest(BaseModel):
    question: str = Field(min_length=10, max_length=2000)

@app.get("/health")
def health():
    return {
        "status": "UP",
        "application": settings.app_name,
        "version": settings.app_version,
        "model": settings.ollama_model,
        "sentry_enabled": bool(settings.sentry_dsn),
    }

@app.get("/sites")
def list_sites():
    data = load_network_data()
    return {"sites": list(data.keys()), "count": len(data), "data_type": "synthetic_demo"}

@app.post("/investigate")
def investigate_endpoint(request: InvestigationRequest):
    try:
        from app.services import run_investigation
        return {"status": "SUCCESS", "investigation": run_investigation(request.question)}
    except Exception as exc:
        sentry_sdk.capture_exception(exc)
        logging.exception("Incident investigation failed")
        raise HTTPException(
            status_code=500,
            detail="Incident investigation failed. Check server logs and Sentry.",
        ) from exc
