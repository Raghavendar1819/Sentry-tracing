import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv
load_dotenv(ROOT / ".env")
from app.tracing.sentry_config import initialize_sentry

initialize_sentry()

BASE_URL = os.getenv("OLLAMA_BASE_URL","http://localhost:11434").rstrip("/")
MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")


def check_ollama():
    url = BASE_URL + "/api/tags"
    with urllib.request.urlopen(url, timeout=5) as response:
        payload = json.loads(response.read().decode("utf-8"))
    names = [item.get("name", "") for item in payload.get("models", [])]
    if not any(name == MODEL or name.startswith(MODEL + ":") for name in names):
        raise RuntimeError(f"Model {MODEL!r} is not present. Available models: {names}")
    return names


def main():
    print("1) Checking Ollama service and model...")
    names = check_ollama()
    print("PASS: Ollama reachable; models:", ", ".join(names))

    print("2) Running actual LangGraph + Ollama incident investigation...")
    from app.agents.graph import investigate
    started = time.perf_counter()
    result = investigate(
        "Investigate high latency at SITE001 in Hyderabad. "
        "Use the network metrics and relevant SOP. Separate facts from hypotheses."
    )
    elapsed = time.perf_counter() - started
    if not result.get("answer", "").strip():
        raise RuntimeError("Agent returned an empty answer.")
    called_tools = [
        call["name"]
        for message in result.get("transcript", [])
        for call in message.get("tool_calls", [])
    ]
    print(f"PASS: agent returned an answer in {elapsed:.2f}s")
    print("Tool calls observed:", called_tools)
    if "get_network_metrics" not in called_tools or "search_sops" not in called_tools:
        raise RuntimeError("The model did not call both required tools. Inspect its tool-calling support.")
    print("\nAgent answer:\n")
    print(result["answer"])

    print("\n3) Checking unknown-site handling...")
    unknown = investigate("Investigate latency at SITE999. Report if measurements are unavailable.")
    if not unknown.get("answer", "").strip():
        raise RuntimeError("Unknown-site test returned an empty answer.")
    print("PASS: agent completed unknown-site investigation without crashing.")
    print(unknown["answer"])

    print("\n4) Sentry delivery")
    if not os.getenv("SENTRY_DSN"):
        print("NOT VERIFIED: SENTRY_DSN is empty. Set it in .env to test remote delivery.")
    else:
        import sentry_sdk
        sentry_sdk.flush(timeout=10)
        print("Flush requested. Confirm the trace appears in Sentry > Traces > AI Spans.")
        print("A successful flush does not by itself prove server-side ingestion.")

    print("\nLIVE VALIDATION COMPLETED. Review the Sentry project to confirm trace ingestion.")


if __name__ == "__main__":
    try:
        main()
    except (urllib.error.URLError, TimeoutError, RuntimeError, Exception) as exc:
        print(f"FAIL: {type(exc).__name__}: {exc}", file=sys.stderr)
        raise SystemExit(1)
