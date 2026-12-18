import pytest
from app.data_access import lookup_network_metrics, find_sops

def test_known_site_metrics():
    site = lookup_network_metrics("site001")
    assert site["site_id"] == "SITE001"
    assert site["latency_ms"] == 350
    assert site["status"] == "DEGRADED"

def test_unknown_site_raises():
    with pytest.raises(ValueError, match="SITE999"):
        lookup_network_metrics("SITE999")

def test_sop_search_returns_congestion_document():
    results = find_sops("network congestion high latency")
    assert results
    assert results[0]["document"] == "network_congestion.txt"

def test_sop_search_no_match():
    assert find_sops("volcano submarine") == []
