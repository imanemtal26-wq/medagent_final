"""
MedAgent AI — LangGraph workflow definition.

Important:
Each human step stops cleanly at END. The API calls the graph again after
patient/physician input. This avoids LangGraph recursion loops while keeping
Supervisor, DiagnosticAgent, PhysicianReview and ReportAgent visible in Studio.
"""

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

from app.state import MedicalState
from app.nodes.supervisor import supervisor_node, supervisor_router
from app.nodes.diagnostic_agent import diagnostic_agent_node
from app.nodes.physician_review import physician_review_node
from app.nodes.report_agent import report_agent_node


def create_graph():
    """Build and compile the MedAgent LangGraph workflow."""

    builder = StateGraph(MedicalState)

    builder.add_node("supervisor", supervisor_node)
    builder.add_node("diagnostic_agent", diagnostic_agent_node)
    builder.add_node("physician_review", physician_review_node)
    builder.add_node("report_agent", report_agent_node)

    builder.add_edge(START, "supervisor")

    builder.add_conditional_edges(
        "supervisor",
        supervisor_router,
        {
            "diagnostic_agent": "diagnostic_agent",
            "physician_review": "physician_review",
            "report_agent": "report_agent",
            "FINISH": END,
        },
    )

    # Stop after each node. Human answers are submitted through API endpoints,
    # then the graph is invoked again with the updated state.
    builder.add_edge("diagnostic_agent", END)
    builder.add_edge("physician_review", END)
    builder.add_edge("report_agent", END)

    memory = MemorySaver()
    return builder.compile(checkpointer=memory)


medagent_graph = create_graph()
