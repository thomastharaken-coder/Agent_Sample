import os

from config import BASE_DIR, AGENT_FOLDER

# =====================================================
# PATHS
# =====================================================
AGENT_DIR = os.path.join(BASE_DIR, AGENT_FOLDER)
os.makedirs(AGENT_DIR, exist_ok=True)

CLIENT_FILE = os.path.join(AGENT_DIR, "bedrock_client.py")
INIT_FILE = os.path.join(AGENT_DIR, "__init__.py")

# Ensure agent folder is a package
if not os.path.exists(INIT_FILE):
    with open(INIT_FILE, "w", encoding="utf-8"):
        pass


# =====================================================
# GENERATE BEDROCK CLIENT (2 CLASSES)
# =====================================================
with open(CLIENT_FILE, "w", encoding="utf-8") as f:
    f.write(
        '''from langchain_aws import ChatBedrock
from langchain_openai import ChatOpenAI

from .config import (
    MODEL_ID,
    AWS_REGION,
    ACCESS_TOKEN,
)


class BedrockLLM1:
    """
    REAL AWS Bedrock implementation.

    Usage:
        llm = BedrockLLM1(model_kwargs={"temperature": 0})
        llm.invoke("Hello")
    """

    def __new__(
        cls,
        model_id=MODEL_ID,
        region_name=AWS_REGION,
        model_kwargs=None,
    ):
        if model_kwargs is None:
            model_kwargs = {}

        return ChatBedrock(
            model_id=model_id,
            region_name=region_name,
            model_kwargs=model_kwargs,
        )


class BedrockLLM:
    """
    OpenAI-backed implementation with BedrockLLM name preserved.

    Usage:
        llm = BedrockLLM(model_kwargs={"temperature": 0})
        llm.invoke("Hello")
    """

    def __new__(
        cls,
        model=MODEL_ID,
        api_key=ACCESS_TOKEN,
        model_kwargs=None,
    ):
        if model_kwargs is None:
            model_kwargs = {}

        return ChatOpenAI(
            model=model,
            api_key=api_key,
            **model_kwargs,
        )
'''
    )

print(f"✅ bedrock_client.py generated successfully at: {CLIENT_FILE}")
