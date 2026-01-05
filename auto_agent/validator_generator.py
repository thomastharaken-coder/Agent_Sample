import os

from config import (
    BASE_DIR,
    AGENT_FOLDER,
)

# =====================================================
# PATHS
# =====================================================
AGENT_DIR = os.path.join(BASE_DIR, AGENT_FOLDER)
os.makedirs(AGENT_DIR, exist_ok=True)

VALIDATOR_FILE = os.path.join(AGENT_DIR, "validator.py")

# =====================================================
# GENERATE validator.py
# =====================================================
with open(VALIDATOR_FILE, "w", encoding="utf-8") as f:
    f.write(
        '''# validator.py
from typing import Dict, Any, List

from langchain_core.messages import SystemMessage, BaseMessage, HumanMessage
from .bedrock_client import BedrockLLM
from .config import MODEL_KWARGS


# =====================================================
# VALIDATOR LLM (NO TOOLS, DETERMINISTIC)
# =====================================================
_validator_llm = BedrockLLM(
    model_kwargs={
        **MODEL_KWARGS,
        "temperature": 0,  # deterministic judgment
    }
)


def invoke_validator(llm, prompt: str) -> str:
    response = llm.invoke([
        SystemMessage(prompt),
        HumanMessage("Respond strictly.")
    ])
    print("Awaiting invokation result..")
    result = response.content.strip().lower()

    print("Validator response\\n", result)
    print("Received invokation result..")

    # HARD ENFORCEMENT
    if result.startswith("pass"):
        return "pass"
    if result.startswith("fail:"):
        return result

    # Anything else is a violation
    return "fail: validator violated response contract"


def validator_node(state: Dict[str, Any]) -> Dict[str, Any]:
    user_query = state.get("user_query", "")
    messages = state.get("messages", [])
    assistant_output = messages[-1].content if messages else ""

    # =====================================================
    # STAGE 1 — FORMAT & CONTRACT VALIDATION
    # =====================================================
    stage1_prompt = f"""
You are a STRICT FORMAT VALIDATOR.

Check ONLY format and response contract.

STRICT RULES TO VALIDATE and pass Assistant Output:
- Output must be valid JSON.
- Exactly ONE JSON object.
- No text outside JSON.
- should be in either of allowed formats ONLY:

SUCCESS:
{{ "status": "success", "sql": "<string>" }}

FAILURE:
{{ "status": "failed", "reason": "<string>" }}

- No extra or missing keys.
- status must be exactly "success" or "failed".

Assistant Output:
{assistant_output}

Your entire response MUST be a SINGLE LINE.
Your response MUST be EXACTLY one of:
- pass
- fail: <short reason>

Do NOT add explanations or extra text.
"""

    print("Invoking format validation...")
    stage1 = invoke_validator(_validator_llm, stage1_prompt)
    print("Format validation result:", stage1)
    print("Format Validated Output..", assistant_output)

    if stage1.startswith("fail"):
        return {
            "validation_status": "fail",
            "validation_reason": stage1,
        }

    # =====================================================
    # STAGE 2 — SQL SEMANTIC VALIDATION
    # =====================================================
    print("Preparing Semantic validation prompt..")

    stage2_prompt = f"""
You are a STRICT SQL VALIDATOR.

Validate the SQL in Assistant Output.

STRICTLY FAIL if:
- The output does not contain a valid SQL query (i.e., no SQL generated).
- The output is not a single, read-only Databricks SELECT query.
- The SQL is syntactically invalid or contains errors.
- The SQL does not fully and correctly answer the user query.
- The SQL references tables, columns, joins, filters, or logic that are not present or supported in the message trace.
- The SQL contradicts any explicit assumptions or constraints mentioned in the message trace.
- If the response contains "status": "success" but no SQL is provided.
- If the response contains "status": "failed" with extra text.

User Query:
{user_query}

Assistant Output:
{assistant_output}

Message Trace:
{messages}

Your entire response MUST be a SINGLE LINE.
Your response MUST be EXACTLY one of:
- pass
- fail: <short reason>

Do not provide any additional text.
"""

    print("Prepared Semantic validation prompt..", stage2_prompt)
    print("Invoking SQL semantic validation...")
    stage2_result = invoke_validator(_validator_llm, stage2_prompt)
    print("SQL semantic validation result:", stage2_result)

    # =====================================================
    # STAGE 3 — FORCED RETRY
    # =====================================================
    if '"status": "failed"' in assistant_output:
        return {
            "validation_status": "fail",
            "validation_reason": "forced retry",
        }

    # =====================================================
    # FINAL DECISION
    # =====================================================
    if stage2_result == "pass":
        return {
            "validation_status": "pass",
            "validation_reason": None,
        }

    return {
        "validation_status": "fail",
        "validation_reason": stage2_result,
    }
'''
    )

print(f"✅ validator.py generated successfully at: {VALIDATOR_FILE}")
