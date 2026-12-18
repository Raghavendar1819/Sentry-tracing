"""Dependency-light access to the bundled synthetic demonstration data."""
import json
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
NETWORK_DATA_FILE = PROJECT_ROOT / "data" / "network_data.json"
SOP_DIRECTORY = PROJECT_ROOT / "data" / "sample_sops"


def load_network_data() -> dict[str, dict[str, Any]]:
    with NETWORK_DATA_FILE.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def lookup_network_metrics(site_id: str) -> dict[str, Any]:
    normalized = site_id.strip().upper()
    site = load_network_data().get(normalized)
    if site is None:
        raise ValueError(f"Network site '{normalized}' was not found in the synthetic demo dataset.")
    return site


def find_sops(query: str, limit: int = 2) -> list[dict[str, Any]]:
    terms = {term for term in query.lower().split() if len(term) > 2}
    matches = []
    for path in sorted(SOP_DIRECTORY.glob("*.txt")):
        content = path.read_text(encoding="utf-8")
        score = sum(1 for term in terms if term in content.lower())
        if score:
            matches.append({"document": path.name, "score": score, "content": content})
    matches.sort(key=lambda item: (-item["score"], item["document"]))
    return matches[:limit]
