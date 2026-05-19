"""Construction du graphe LangGraph — workflow médical multi-agents."""

from __future__ import annotations

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from backend.app.nodes.diagnostic_agent import diagnostic_agent_node
from backend.app.nodes.physician_review import physician_review_node
from backend.app.nodes.report_agent import report_agent_node
from backend.app.nodes.supervisor import route_supervisor, supervisor_node
from backend.app.state import GraphState

SUPERVISOR = "supervisor"
DIAGNOSTIC_AGENT = "diagnostic_agent"
PHYSICIAN_REVIEW = "physician_review"
REPORT_AGENT = "report_agent"


def build_graph():
    """
    Workflow strict avec interruptions LangGraph (patient + médecin).
    """
    workflow = StateGraph(GraphState)

    workflow.add_node(SUPERVISOR, supervisor_node)
    workflow.add_node(DIAGNOSTIC_AGENT, diagnostic_agent_node)
    workflow.add_node(PHYSICIAN_REVIEW, physician_review_node)
    workflow.add_node(REPORT_AGENT, report_agent_node)

    workflow.add_edge(START, SUPERVISOR)

    workflow.add_conditional_edges(
        SUPERVISOR,
        route_supervisor,
        {
            DIAGNOSTIC_AGENT: DIAGNOSTIC_AGENT,
            PHYSICIAN_REVIEW: PHYSICIAN_REVIEW,
            REPORT_AGENT: REPORT_AGENT,
            "__end__": END,
        },
    )

    workflow.add_edge(DIAGNOSTIC_AGENT, SUPERVISOR)
    workflow.add_edge(PHYSICIAN_REVIEW, SUPERVISOR)
    workflow.add_edge(REPORT_AGENT, SUPERVISOR)

    memory = MemorySaver()
    graph = workflow.compile(checkpointer=memory)
    return graph


graph = build_graph()
