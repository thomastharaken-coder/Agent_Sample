from typing import List, Any, TypedDict, Annotated, Dict
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import AnyMessage
from .sales_agent_brain import (
    intent_planner_node,  # Intent decomposition
    resolve_and_execute_intents_node,  # Table lookups and key info extraction
    candidate_selection_and_schema_hydration,  # Candidate selection and schema hydration
    sql_generation,  # SQL generation node
    validate_sql  # SQL validation node
)

# =========================================================
# STATE
# =========================================================

class State(TypedDict):
    # LangGraph-managed
    messages: Annotated[List[AnyMessage], add_messages]  # Message history
    
    # Session
    user: str  # User ID
    thread_id: str  # Thread ID
    user_query: str
    
    # Planner output
    intents: List[str]  # List of intents identified by the intent planner
        
    # SQL query and validation feedback
    sql_query: str  # Generated SQL query
    validation_feedback: str  # Feedback after SQL validation
    validation_status:str
    
    # Additional fields to hold key info for schema generation
    dimension_key_info: Dict[str, Any]  # Dimension key information
    fact_key_info: Dict[str, Any]  # Fact key information
    all_candidates: List[Dict[str, Any]]  # Candidate tables selected for the query
    selected_candidates: List[Dict[str, Any]]  # Candidate tables selected for the query
    
    # Hydrated data for selected serials
    hydrated_data: List[Dict[str, Any]]  # Hydrated sales data for the selected serials

# =========================================================
# GRAPH
# =========================================================

memory = MemorySaver()
graph = StateGraph(State)

# Add the nodes to the graph (intent decomposition, execution, candidate selection, schema hydration, SQL generation, and validation)
graph.add_node("intent_planner", intent_planner_node)  # Intent decomposition
graph.add_node("intent_executor", resolve_and_execute_intents_node)  # Table lookups and key info extraction
graph.add_node("sql_generation", sql_generation)  # SQL generation node
graph.add_node("sql_validation", validate_sql)  # SQL validation node

# Define the edges between the nodes to form the expanded flow
graph.add_edge(START, "intent_planner")
graph.add_edge("intent_planner", "intent_executor")
graph.add_edge("intent_executor", "sql_generation")  # Transition to candidate selection and schema hydration
graph.add_edge("sql_generation", "sql_validation")  # Transition to SQL validation
graph.add_edge("sql_validation", END)

# Compile the workflow with checkpointing memory
workflow = graph.compile(checkpointer=memory)
