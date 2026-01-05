import os
import re
from typing import Any, Dict, Optional

from config import BASE_DIR, CATALOG, SCHEMA, ALL_TABLES, MD_FOLDER, AGENT_FOLDER

# =====================================================
# PATHS
# =====================================================
MD_DIR = os.path.join(BASE_DIR, MD_FOLDER)
TOOLS_DIR = os.path.join(BASE_DIR, AGENT_FOLDER)

os.makedirs(TOOLS_DIR, exist_ok=True)

TOOL_FILE = os.path.join(TOOLS_DIR, "tool.py")
INIT_FILE = os.path.join(TOOLS_DIR, "__init__.py")

# Ensure tools is a package
if not os.path.exists(INIT_FILE):
    with open(INIT_FILE, "w", encoding="utf-8"):
        pass

# =====================================================
# HELPERS
# =====================================================
def sanitize(name: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_]", "_", name)

# =====================================================
# GENERATE TOOL FILE
# =====================================================
tool_functions = []

with open(TOOL_FILE, "w", encoding="utf-8") as f:
    # -------- imports --------
    f.write(
        """import os
from typing import Any, Dict, Optional
from langchain_core.tools import tool

from .config import BASE_DIR, MD_FOLDER

MD_DIR = os.path.join(BASE_DIR, MD_FOLDER)

"""
    )

    # -------- tool functions --------
    for table in ALL_TABLES:
        tool_name = sanitize(f"{CATALOG}_{SCHEMA}_{table}")
        tool_functions.append(tool_name)

        f.write(
            f'''
@tool("{tool_name}")
def {tool_name}(input: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Tool: {tool_name}

    Purpose:
    - Returns schema information for table {CATALOG}.{SCHEMA}.{table}
    - Read-only schema access

    Input:
    - input (optional dict): currently unused, reserved for future extensions

    Output:
    - dict with status, metadata, and schema markdown
    """
    table_fqdn = "{CATALOG}.{SCHEMA}.{table}"
    md_path = os.path.join(MD_DIR, "{table}.md")

    try:
        if not os.path.exists(md_path):
            return {{
                "status": "error",
                "tool_name": "{tool_name}",
                "table": table_fqdn,
                "error": f"Schema markdown file not found: {{md_path}}"
            }}

        with open(md_path, "r", encoding="utf-8") as f_md:
            schema_md = f_md.read()

        return {{
            "status": "success",
            "tool_name": "{tool_name}",
            "table": table_fqdn,
            "schema_md": schema_md
        }}

    except Exception as e:
        return {{
            "status": "error",
            "tool_name": "{tool_name}",
            "table": table_fqdn,
            "error": str(e)
        }}
'''
        )

    # -------- tool registry --------
    f.write("\n# =====================================================\n")
    f.write("# TOOL REGISTRY\n")
    f.write("# =====================================================\n\n")
    f.write("ALL_TOOLS = [\n")
    for fn in tool_functions:
        f.write(f"    {fn},\n")
    f.write("]\n")

print(f"✅ Tools generated successfully at: {TOOL_FILE}")
