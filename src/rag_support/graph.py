from typing import TypedDict

from langchain_core.documents import Document

from .hitl import EscalationTicket, create_ticket
from .rag import format_context, generate_answer
from .routing import RouteDecision, decide_route
from .vector_store import retrieve


class SupportState(TypedDict, total=False):
    query: str
    retrieved_docs: list[Document]
    scores: list[float]
    route: RouteDecision
    answer: str
    ticket: EscalationTicket


def process_node(state: SupportState) -> SupportState:
    query = state["query"]
    retrieval_results = retrieve(query)
    docs = [doc for doc, _score in retrieval_results]
    scores = [float(score) for _doc, score in retrieval_results]
    route = decide_route(query, scores)
    return {**state, "retrieved_docs": docs, "scores": scores, "route": route}


def output_node(state: SupportState) -> SupportState:
    route = state["route"]
    docs = state.get("retrieved_docs", [])
    context = format_context(docs)

    if route.should_escalate:
        ticket = create_ticket(state["query"], route.reason, context)
        answer = (
            "I could not answer this with enough confidence from the knowledge base. "
            f"I created escalation ticket {ticket.ticket_id} for a human support agent."
        )
        return {**state, "answer": answer, "ticket": ticket}

    return {**state, "answer": generate_answer(state["query"], docs)}


def build_graph():
    """Build the required two-node LangGraph workflow: Process -> Output."""
    try:
        from langgraph.graph import END, StateGraph
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("Install dependencies with: pip install -r requirements.txt") from exc

    graph = StateGraph(SupportState)
    graph.add_node("process", process_node)
    graph.add_node("output", output_node)
    graph.set_entry_point("process")
    graph.add_edge("process", "output")
    graph.add_edge("output", END)
    return graph.compile()


def answer_query(query: str) -> SupportState:
    graph = build_graph()
    return graph.invoke({"query": query})

