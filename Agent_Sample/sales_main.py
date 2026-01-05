# main.py
from typing import Any, Dict
import uuid

from bedrock_agentcore import BedrockAgentCoreApp
from agents.sales_agent_workflow import workflow

DEFAULT_AGENT_NAME = "Sales_Agent"
DEFAULT_USER = "system_user"

app = BedrockAgentCoreApp()

@app.entrypoint
def invoke(payload: Dict[str, Any]) -> Dict[str, Any]:
    # 1️⃣ Extract prompt
    user_prompt = payload.get("prompt") or payload.get("input") or ""

    # 2️⃣ Resolve identifiers
    thread_id = (
        payload.get("thread_id")
        or payload.get("session_id")
        or str(uuid.uuid4())
    )

    user = (
        payload.get("user")
        or payload.get("username")
        or DEFAULT_USER
    )

    # 3️⃣ Build LangGraph state
    state_input = {
        "messages": [
            {"role": "user", "content": user_prompt}
        ],
        "user": user,
        "thread_id": thread_id
    }

    # 4️⃣ Invoke workflow
    try:
        result_state = workflow.invoke(
            state_input,
            config={"thread_id": thread_id}
        )


        # Extract SQL query, validation status, and validation feedback from result_state
        
        validation_status = result_state.get("validation_status", "failed")
        validation_feedback = result_state.get("validation_feedback", "No feedback available.")
        generated_sql = result_state.get("sql_query", "")


        # Determine what to return based on validation status
        if validation_status == "passed":
            # Return generated SQL if validation passed
            return {
                "generated_sql": generated_sql,
                "validation_feedback": "SQL validation passed.",
                "user_query": user_prompt,
                "validation_status": validation_status
            }
        else:
            # Return feedback if validation failed
            return {
                "validation_feedback": validation_feedback,
                "user_query": user_prompt,
                "generated_sql": generated_sql,  # Return the generated SQL even if it failed for context
                "validation_status": validation_status
            }

    except Exception as e:
        return {
            "agent": DEFAULT_AGENT_NAME,
            "user": user,
            "thread_id": thread_id,
            "error": str(e)
        }

if __name__ == "__main__":
    app.run()
