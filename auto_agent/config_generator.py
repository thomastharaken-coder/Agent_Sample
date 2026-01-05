# config_generator.py
import os
from textwrap import dedent

import config as root_config


def main():
    # =====================================================
    # PATHS
    # =====================================================
    agent_dir = os.path.join(
        root_config.BASE_DIR,
        root_config.AGENT_FOLDER
    )
    os.makedirs(agent_dir, exist_ok=True)

    config_path = os.path.join(agent_dir, "config.py")

    # =====================================================
    # GENERATE AGENT CONFIG
    # =====================================================
    with open(config_path, "w", encoding="utf-8") as f:
        f.write(
            dedent(
                f"""
                # Auto-generated agent config
                # DO NOT EDIT MANUALLY
                from pathlib import Path

                # =====================================================
                # PATHS
                # =====================================================
                
                BASE_DIR = r\"\"\"{root_config.BASE_DIR}\"\"\"
                MD_FOLDER = "{root_config.MD_FOLDER}"
                PROMPT_FOLDER = "{root_config.PROMPT_FOLDER}"
                GENERATOR_PROMPT = Path(__file__).resolve().parent
                VALIDATOR_PROMPT = "{root_config.VALIDATOR_PROMPT}"
                TOKEN_FILE = Path(__file__).resolve().parent.parent.parent / "API_KEY.txt"

                # =====================================================
                # AGENT BEHAVIOR
                # =====================================================
                MAX_HISTORY = {root_config.MAX_HISTORY}

                # =====================================================
                # MODEL CONFIGURATION
                # =====================================================
                MODEL_ID = "{root_config.MODEL_ID}"
                AWS_REGION = "{root_config.AWS_REGION}"
                
                with open(TOKEN_FILE) as f:
                    ACCESS_TOKEN = f.read()

                MODEL_KWARGS = {root_config.MODEL_KWARGS}
                """
            ).lstrip()
        )

    print(f"✅ Agent config.py generated at: {config_path}")


if __name__ == "__main__":
    main()
