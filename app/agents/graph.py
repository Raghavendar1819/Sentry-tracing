from typing import Annotated, TypedDict

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_ollama import ChatOllama
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

from app.config import settings
from app.tools.network_tools import get_network_metrics, search_sops
from app.tracing.spans import traced_span


SYSTEM_PROMPT = '''
You are NetOps Intelligence, a careful telecom incident investigation assistant.
Use tools to inspect evidence. For a specific site, call get_network_metrics.
Search troubleshooting procedures with search_sops before recommending actions.
Never invent measurements, sites, historical trends, or actions taken.
Separate observed facts from hypotheses. If site lookup fails, state that data is unavailable.
You recommend actions only; you never claim to have changed network equipment.
All supplied network data is synthetic demonstration data.
Return: incident summary; observed network evidence; possible root cause and uncertainty;
supporting SOP; recommended actions; risk assessment.
'''.strip()

TOOLS = [get_network_metrics, search_sops]


class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


def build_graph(model=None):
    llm = model or ChatOllama(
        model=settings.ollama_model,
        base_url=settings.ollama_base_url,
        temperature=0,
        client_kwargs={"timeout": settings.ollama_timeout},
    )
    llm_with_tools = llm.bind_tools(TOOLS)

    def assistant_node(state: AgentState):
        with traced_span(
            "gen_ai.request",
            f"ollama:{settings.ollama_model}",
            {
                "gen_ai.system": "ollama",
                "gen_ai.request.model": settings.ollama_model,
                "gen_ai.operation.name": "chat",
            },
        ) as span:
            response = llm_with_tools.invoke(
                [SystemMessage(content=SYSTEM_PROMPT), *state["messages"]]
            )
            usage = getattr(response, "usage_metadata", None)
            if usage:
                for source, target in (
                    ("input_tokens", "gen_ai.usage.input_tokens"),
                    ("output_tokens", "gen_ai.usage.output_tokens"),
                    ("total_tokens", "gen_ai.usage.total_tokens"),
                ):
                    if source in usage:
                        span.set_data(target, usage[source])
            return {"messages": [response]}

    def route_after_assistant(state: AgentState):
        return "tools" if getattr(state["messages"][-1], "tool_calls", None) else END

    graph = StateGraph(AgentState)
    graph.add_node("assistant", assistant_node)
    # Tool errors are returned to the model so it can explain missing data
    # instead of aborting the complete investigation request.
    graph.add_node("tools", ToolNode(TOOLS, handle_tool_errors=True))
    graph.add_edge(START, "assistant")
    graph.add_conditional_edges(
        "assistant",
        route_after_assistant,
        {"tools": "tools", END: END},
    )
    graph.add_edge("tools", "assistant")
    return graph.compile()


def investigate(question: str, model=None) -> dict:
    graph = build_graph(model=model)
    with traced_span(
        "gen_ai.invoke_agent",
        "netops_incident_investigation",
        {
            "question_length": len(question),
            "gen_ai.agent.name": "NetOps Intelligence",
        },
    ):
        result = graph.invoke({"messages": [HumanMessage(content=question)]})

    messages = result["messages"]
    transcript = []
    for message in messages:
        entry = {
            "message_type": getattr(message, "type", message.__class__.__name__),
            "content": str(getattr(message, "content", ""))[:6000],
        }
        calls = getattr(message, "tool_calls", None)
        if calls:
            entry["tool_calls"] = [
                {"name": call.get("name"), "args": call.get("args", {})}
                for call in calls
            ]
        if getattr(message, "name", None):
            entry["name"] = message.name
        transcript.append(entry)

    return {"answer": str(messages[-1].content), "transcript": transcript}
