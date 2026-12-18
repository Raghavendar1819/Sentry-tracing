import json

from langchain_core.tools import tool

from app.data_access import lookup_network_metrics, find_sops
from app.tracing.spans import traced_span


@tool
def get_network_metrics(site_id: str) -> str:
    """Get synthetic telecom measurements for a site ID such as SITE001."""
    with traced_span(
        "gen_ai.execute_tool",
        "get_network_metrics",
        {
            "gen_ai.tool.name": "get_network_metrics",
            "site_id": site_id,
        },
    ) as span:
        result = lookup_network_metrics(site_id)
        span.set_data("site_status", result.get("status", "unknown"))
        span.set_data("gen_ai.tool.call.result", json.dumps(result))
        return json.dumps(result)


@tool
def search_sops(query: str) -> str:
    """Search local telecom troubleshooting SOP documents for a problem description."""
    with traced_span(
        "gen_ai.execute_tool",
        "search_sops",
        {
            "gen_ai.tool.name": "search_sops",
            "query_length": len(query),
        },
    ) as span:
        results = find_sops(query)
        span.set_data("documents_found", len(results))
        if not results:
            return "No matching SOP documents found."
        compact = [
            {
                "document": item["document"],
                "score": item["score"],
                "content": item["content"][:5000],
            }
            for item in results
        ]
        output = json.dumps(compact)
        span.set_data("gen_ai.tool.call.result", output[:5000])
        return output
