import os

from config import BASE_DIR, AGENT_FOLDER

# =====================================================
# PATHS
# =====================================================
AGENT_DIR = os.path.join(BASE_DIR, AGENT_FOLDER)
os.makedirs(AGENT_DIR, exist_ok=True)

WORKFLOW_FILE = os.path.join(AGENT_DIR, "workflow.py")
INIT_FILE = os.path.join(AGENT_DIR, "__init__.py")

# Ensure agent folder is a package
if not os.path.exists(INIT_FILE):
    with open(INIT_FILE, "w", encoding="utf-8"):
        pass


# =====================================================
# GENERATE workflow.py
# =====================================================
with open(WORKFLOW_FILE, "w", encoding="utf-8") as f:
    f.write(
        '''from typing import List, Annotated
from typing_extensions import TypedDict

from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import ToolNode, tools_condition

from langchain_core.messages import AnyMessage, SystemMessage, HumanMessage

from .brain import chatbot_node
from .validator import validator_node
from .executor import executor_node
from .tool import ALL_TOOLS

MAX_RETRIES = 3


# =====================================================
# STATE
# =====================================================
class State(TypedDict, total=False):
    messages: Annotated[List[AnyMessage], add_messages]
    user: str
    user_query: str
    thread_id: str
    retries: int
    validation_status: str
    validation_reason: str
    sql_query: str
    execution_status: str


# =====================================================
# RETRY HANDLER
# =====================================================
def increment_retry(state: State) -> dict:
    feedback = state.get("validation_reason", "")
    print("Retry:", state.get("retries", 0) + 1)
    print("Validation reason:", feedback)

    retry_msg = HumanMessage(
        content=f"""
Validator feedback:
{feedback}

Fix the above issues strictly and regenerate the answer.
"""
    )

    return {
        "retries": state.get("retries", 0) + 1,
        "messages": [retry_msg],
    }


def validation_router(state: State) -> str:
    if state.get("validation_status") == "pass":
        return "executor"

    if state.get("retries", 0) >= MAX_RETRIES:
        return "end"

    return "retry"


# =====================================================
# GRAPH
# =====================================================
memory = MemorySaver()
builder = StateGraph(State)

# Nodes
builder.add_node("chatbot", chatbot_node)
builder.add_node("tools", ToolNode(ALL_TOOLS))
builder.add_node("validator", validator_node)
builder.add_node("increment_retry", increment_retry)
builder.add_node("executor", executor_node)

# Entry
builder.add_edge(START, "chatbot")

# =====================================================
# CHATBOT TOOL LOOP (ONLY PLACE WHERE TOOLS EXIST)
# =====================================================
builder.add_conditional_edges(
    "chatbot",
    tools_condition,
    {
        "tools": "tools",
        "__end__": "validator",
    }
)

builder.add_edge("tools", "chatbot")

# =====================================================
# VALIDATION (NO TOOLS, SINGLE PASS)
# =====================================================
builder.add_conditional_edges(
    "validator",
    validation_router,
    {
        "retry": "increment_retry",
        "executor": "executor",
        "end": END,
    }
)

builder.add_edge("increment_retry", "chatbot")
builder.add_edge("executor", END)

# =====================================================
# COMPILE
# =====================================================
workflow = builder.compile(checkpointer=memory)
'''
    )

print(f"✅ workflow.py generated successfully at: {WORKFLOW_FILE}")
