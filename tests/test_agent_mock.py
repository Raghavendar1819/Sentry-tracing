import pytest
pytest.importorskip("langchain_core")
pytest.importorskip("langgraph")
from langchain_core.messages import AIMessage, HumanMessage
from app.agents.graph import build_graph

class FakeToolCallingModel:
    def __init__(self): self.calls = 0
    def bind_tools(self, tools): self.tools = {item.name: item for item in tools}; return self
    def invoke(self, messages):
        self.calls += 1
        if self.calls == 1:
            return AIMessage(content="", tool_calls=[
                {"name":"get_network_metrics","args":{"site_id":"SITE001"},"id":"call_1","type":"tool_call"},
                {"name":"search_sops","args":{"query":"network congestion high latency"},"id":"call_2","type":"tool_call"},
            ])
        return AIMessage(content="SITE001 is degraded. Congestion is a possible cause based on synthetic measurements and SOP.")

def test_langgraph_tool_cycle_without_ollama():
    graph = build_graph(model=FakeToolCallingModel())
    result = graph.invoke({"messages":[HumanMessage(content="Investigate SITE001 latency")]})
    assert "possible cause" in result["messages"][-1].content
    assert len([m for m in result["messages"] if getattr(m, "type", "") == "tool"]) == 2
