from langchain_aws import ChatBedrock


class BedrockLLM:
    """
    Factory: BedrockLLM() directly returns a ChatBedrock instance.

    Usage:
        llm = BedrockLLM()
        result = llm.invoke("Hello")

    This avoids wrappers and is fully LangGraph-compatible.
    """

    def __new__(cls,
                model_id="anthropic.claude-3-5-sonnet-20241022-v2:0",#"anthropic.claude-3-5-sonnet-20240620-v1:0",
                region_name="us-west-2",
                model_kwargs=None):

        # Ensure model_kwargs is always a dict
        if model_kwargs is None:
            model_kwargs = {}

        # Return a real ChatBedrock instance
        return ChatBedrock(
            model_id=model_id,
            region_name=region_name,
            model_kwargs=model_kwargs,
        )
