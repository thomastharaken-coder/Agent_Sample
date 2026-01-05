import os
from config import BASE_DIR, AGENT_FOLDER, AGENT_NAME

# =====================================================
# PATHS
# =====================================================
AGENT_MAIN_FILE = os.path.join(BASE_DIR, "agent_main.py")
TEST_MAIN_FILE = os.path.join(BASE_DIR, "test_main.py")

# =====================================================
# agent_main.py TEMPLATE (NO f-strings)
# =====================================================
AGENT_MAIN_TEMPLATE = """
# agent_main.py
from typing import Any, Dict
import uuid

from bedrock_agentcore import BedrockAgentCoreApp
from __AGENT_FOLDER__.workflow import workflow

DEFAULT_AGENT_NAME = "__AGENT_NAME__"
DEFAULT_USER = "system_user"

app = BedrockAgentCoreApp()


def extract_json_block(text: str):
    if not text or not isinstance(text, str):
        return None

    start = text.find("{")
    end = text.rfind("}")

    if start == -1 or end == -1 or end <= start:
        return None

    return text[start:end + 1]


def _clean_value(val: str) -> str:
    \"\"\"Remove surrounding quotes and trailing braces.\"\"\"
    val = val.strip()
    if val.startswith('"'):
        val = val[1:]
    if val.endswith('"'):
        val = val[:-1]
    return val.strip()


def parse_llm_response(text: str) -> Dict[str, Any]:
    block = extract_json_block(text)

    if not block:
        return {
            "status": "failed",
            "reason": "No JSON-like block found in assistant response",
            "raw_response": text
        }

    lower = block.lower()

    # ---------- SUCCESS ----------
    if '"status"' in lower and '"success"' in lower:
        sql_idx = block.find('"sql"')
        if sql_idx == -1:
            return {
                "status": "failed",
                "reason": "Success response missing sql field",
                "raw_response": block
            }

        sql_part = block[sql_idx:]
        sql_value = sql_part.split(":", 1)[1]
        sql_value = sql_value.rsplit("}", 1)[0]

        return {
            "status": "success",
            "sql": _clean_value(sql_value)
        }

    # ---------- FAILURE ----------
    if '"status"' in lower and '"failed"' in lower:
        reason_idx = block.find('"reason"')
        if reason_idx == -1:
            return {
                "status": "failed",
                "reason": "Failure response missing reason field",
                "raw_response": block
            }

        reason_part = block[reason_idx:]
        reason_value = reason_part.split(":", 1)[1]
        reason_value = reason_value.rsplit("}", 1)[0]

        return {
            "status": "failed",
            "reason": _clean_value(reason_value)
        }

    # ---------- UNKNOWN ----------
    return {
        "status": "failed",
        "reason": "Could not determine response status",
        "raw_response": block
    }


@app.entrypoint
def invoke(payload: Dict[str, Any]) -> Dict[str, Any]:
    user_prompt = payload.get("prompt") or payload.get("input") or ""

    thread_id = payload.get("thread_id") or payload.get("session_id") or str(uuid.uuid4())
    user = payload.get("user") or payload.get("username") or DEFAULT_USER

    state_input = {
        "messages": [{"role": "user", "content": user_prompt}],
        "user": user,
        "thread_id": thread_id
    }

    try:
        result_state = workflow.invoke(state_input, config={"thread_id": thread_id})
        msgs = result_state.get("messages") or []

        if not msgs:
            return {
                "agent": DEFAULT_AGENT_NAME,
                "user": user,
                "thread_id": thread_id,
                "status": "failed",
                "reason": "No messages returned from workflow"
            }

        last = msgs[-1]
        content = getattr(last, "content", None) or (
            last.get("content") if isinstance(last, dict) else ""
        )

        parsed = parse_llm_response(content)

        return {
            "agent": DEFAULT_AGENT_NAME,
            "user": user,
            "thread_id": thread_id,
            **parsed
        }

    except Exception as e:
        return {
            "agent": DEFAULT_AGENT_NAME,
            "user": user,
            "thread_id": thread_id,
            "status": "error",
            "error": str(e)
        }


if __name__ == "__main__":
    app.run()
"""

# =====================================================
# test_main.py TEMPLATE
# =====================================================
TEST_MAIN_TEMPLATE = """
# test_main.py
import uuid
from agent_main import invoke

if __name__ == "__main__":
    USER_ID = "__AGENT_NAME___Test_Main"
    THREAD_ID = str(uuid.uuid4())

    print("=== __AGENT_NAME__ AGENT TEST ===")
    print(f"Thread ID: {THREAD_ID}")
    print("Type 'exit' to quit.\\n")

    while True:
        user_text = input("You: ").strip()

        if not user_text:
            continue

        if user_text.lower() in ("exit", "quit"):
            break

        payload = {
            "prompt": user_text,
            "user": USER_ID,
            "thread_id": THREAD_ID
        }

        try:
            print(f"Sending payload to invoke: {payload}")
            result = invoke(payload)
            print(f"Received result: {result}")
        except Exception as e:
            print("Error during workflow invocation:", e)
            continue

        if result.get("status") == "success":
            print("Assistant SQL:")
            print(result.get("sql"))
        else:
            print("Assistant failed:")
            print(result.get("reason") or result.get("error"))
"""

# =====================================================
# WRITE FILES
# =====================================================
agent_main_code = (
    AGENT_MAIN_TEMPLATE
    .replace("__AGENT_FOLDER__", AGENT_FOLDER)
    .replace("__AGENT_NAME__", AGENT_NAME)
)

test_main_code = (
    TEST_MAIN_TEMPLATE
    .replace("__AGENT_NAME__", AGENT_NAME)
)

with open(AGENT_MAIN_FILE, "w", encoding="utf-8") as f:
    f.write(agent_main_code)

with open(TEST_MAIN_FILE, "w", encoding="utf-8") as f:
    f.write(test_main_code)

print("✅ agent_main.py and test_main.py generated successfully")
