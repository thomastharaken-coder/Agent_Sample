import os

from config import (
    BASE_DIR,
    AGENT_FOLDER,
    PROMPT_FOLDER,
    MAX_HISTORY,
)

# =====================================================
# PATHS
# =====================================================
AGENT_DIR = os.path.join(BASE_DIR, AGENT_FOLDER)
os.makedirs(AGENT_DIR, exist_ok=True)
print(AGENT_DIR)

BRAIN_FILE = os.path.join(AGENT_DIR, "brain.py")

# =====================================================
# GENERATE BRAIN FILE
# =====================================================
with open(BRAIN_FILE, "w", encoding="utf-8") as f:
    f.write(
        f'''# brain.py
from typing import Any, Dict, List
import os
import json

from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
    AIMessage,
    BaseMessage,
    ToolMessage,
)

from .bedrock_client import BedrockLLM
from .config import BASE_DIR, PROMPT_FOLDER, GENERATOR_PROMPT, MAX_HISTORY, MODEL_KWARGS

# Import generated tools
from .tool import ALL_TOOLS


# =====================================================
# LOAD SYSTEM PROMPT
# =====================================================
PROMPT_PATH = os.path.join(
    BASE_DIR,
    PROMPT_FOLDER,
    f"{{GENERATOR_PROMPT}}.json",
)

if not os.path.exists(PROMPT_PATH):
    raise FileNotFoundError(f"System prompt file not found: {{PROMPT_PATH}}")

with open(PROMPT_PATH, "r", encoding="utf-8") as f:
    prompt_json = json.load(f)

if "system_prompt" not in prompt_json:
    raise ValueError("Prompt JSON must contain 'system_prompt'")

SYSTEM_MESSAGE = SystemMessage(
    content=prompt_json["system_prompt"]
)


# =====================================================
# LLM INITIALIZATION (ONCE PER PROCESS)
# =====================================================
_llm = BedrockLLM(model_kwargs=MODEL_KWARGS)

try:
    _llm_with_tools = _llm.bind_tools(ALL_TOOLS)
except Exception:
    _llm_with_tools = _llm


# =====================================================
# LANGGRAPH NODE
# =====================================================
def chatbot_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    LangGraph-compatible chat node.

    - Trims history using MAX_HISTORY (HumanMessage-based)
    - Prepends system prompt
    - Supports tool calls
    """

    raw_history: List[Any] = state.get("messages") or []

    human_idxs = [
        i for i, m in enumerate(raw_history)
        if isinstance(m, HumanMessage)
    ]

    if len(human_idxs) > MAX_HISTORY:
        start_idx = human_idxs[-MAX_HISTORY]
    else:
        start_idx = 0

    trimmed_history = raw_history[start_idx:]

    payload = [
        SYSTEM_MESSAGE,
        *trimmed_history,
    ]

    ai_msg = _llm_with_tools.invoke(payload)

    return {{
        "messages": [ai_msg]
    }}
'''
    )

print(f"✅ brain.py generated successfully at: {BRAIN_FILE}")
