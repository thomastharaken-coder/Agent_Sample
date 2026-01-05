# config.py

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent / "Generated_Agent"
TOKEN_FILE = Path(__file__).resolve().parent.parent / "API_KEY.txt"


AGENT_NAME = "Agent"
MD_FOLDER = "tables_md"
AGENT_FOLDER = "agent"
PROMPT_FOLDER = "sql_generator_prompt"
GENERATOR_PROMPT = "sql_generator_prompt"
VALIDATOR_PROMPT = "sql_validator_prompt"
TEST_FOLDER = "test"
MAX_HISTORY = 5

# =====================================================
# MODEL CONFIGURATION
# =====================================================
MODEL_ID = "anthropic.claude-3-5-sonnet-20241022-v2:0"
AWS_REGION = "us-west-2"

MODEL_KWARGS = {
    "temperature": 0,      # deterministic output
    "top_p": 1,            # full probability mass
    "max_tokens": 1024     # enough for long SQL
}

SERVER_HOSTNAME="tmna-tbdp-dev.cloud.databricks.com"
HTTP_PATH="/sql/1.0/warehouses/cc2aed8cb31d426b"
# =====================================================
# READ TOKEN
# =====================================================
with open(TOKEN_FILE) as f:
    ACCESS_TOKEN = f.read()

CATALOG = "tbdp_catalog_dev"
SCHEMA = "vlc_ing"



ALL_TABLES = [
    "dealer_dim",
    "model_attribute_dim",
    "pipeline_summary_fact",
    "sales_stock_summary_fact",
]
