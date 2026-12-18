# NetOps Intelligence

Local-first telecom incident investigation demo using FastAPI, LangGraph, Ollama and optional Sentry tracing.

**All network measurements in this repository are synthetic demonstration data.** This is not a production network-management system.

## Requirements
- Python 3.11 or 3.12 recommended
- Ollama installed and running
- A tool-calling-capable model; default: `qwen2.5:7b`

## Windows setup

Install Ollama from https://ollama.com/download/windows, then:

```powershell
ollama pull qwen2.5:7b
ollama list
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

If PowerShell blocks activation:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## Configure Sentry
1. Create a Sentry project using the Python platform.
2. Paste its DSN into `SENTRY_DSN` in `.env`.
3. Keep `SENTRY_SEND_DEFAULT_PII=false` unless you have reviewed the privacy implications.
4. Restart the API.

Sentry is disabled when DSN is empty. Custom spans wrap the agent, model invocation and tool execution. Automatic LangChain integration is enabled when supported by the installed Sentry SDK. Verify actual spans in your own Sentry project; token usage may not be exposed by every Ollama/model/SDK combination.

## Run
```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
Open http://127.0.0.1:8000/docs

## Example request
POST `/investigate`:
```json
{
  "question": "Investigate high network latency at SITE001 in Hyderabad. Identify the likely cause and recommend actions."
}
```

Try an unknown site:
```json
{
  "question": "Investigate latency at SITE999 and explain what data is missing."
}
```
The agent must report missing data, not invent measurements.

## Tests
```powershell
pytest -q
```
Tests do not require a running Ollama service or Sentry DSN. They exercise deterministic tools, the API, and a mocked LangGraph tool cycle. They do not prove live model inference or remote Sentry delivery.

## Endpoints
- `GET /health`
- `GET /sites`
- `POST /investigate`

## Limitations
- Synthetic data only.
- SOP search is keyword-based baseline retrieval, not semantic RAG.
- Risk assessment is based on observed metrics and model reasoning, not a trained predictive model.
- Agent recommends actions only; it never changes network equipment.
- No production/customer information should be sent to the model or telemetry.
- Real latency, cost, traces, and token counts must be measured in your environment. Do not fabricate challenge evidence.


## Live integration validation (requires your local services)

After installing requirements and starting Ollama, run:

```powershell
python scripts/live_validation.py
```

This script checks that Ollama is reachable, verifies the configured model is installed,
runs a real LangGraph investigation, confirms the model called both required tools,
and exercises the unknown-site path. If `SENTRY_DSN` is set, it requests an SDK flush.
You must still open Sentry and verify that the trace was ingested; a local flush is not
proof of remote receipt.

For the challenge, capture genuine screenshots from Sentry showing the agent run,
LLM request, tool spans, and a failed/handled tool call. Token counts and cost depend
on whether the Ollama/LangChain response includes usage metadata and whether Sentry
can map the model/provider pricing. Never invent or manually label estimated values
as observed token/cost data.
