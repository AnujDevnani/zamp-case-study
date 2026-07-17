from langgraph.graph import StateGraph, END
from .schema import GraphState
from .nodes import ingest_node, extract_node, match_node, validate_node, decide_node

def build_graph():
    workflow = StateGraph(GraphState)
    
    workflow.add_node("ingest", ingest_node)
    workflow.add_node("extract", extract_node)
    workflow.add_node("match", match_node)
    workflow.add_node("validate", validate_node)
    workflow.add_node("decide", decide_node)
    
    workflow.set_entry_point("ingest")
    
    workflow.add_edge("ingest", "extract")
    workflow.add_edge("extract", "match")
    workflow.add_edge("match", "validate")
    workflow.add_edge("validate", "decide")
    workflow.add_edge("decide", END)
    
    return workflow.compile()

app_graph = build_graph()
