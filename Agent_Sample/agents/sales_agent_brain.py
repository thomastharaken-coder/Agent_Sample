import json
import logging
from typing import Dict, Any, List
from langchain_core.messages import HumanMessage, SystemMessage
from .bedrock_client import BedrockLLM
from .sales_agent_tools import (
    abbreviation_lookup,
    table_retrieval_from_kb,
    sales_table_lookup,  # Schema hydration
    table_key_lookup  # New tool for key information
)

# ============================================================
# SETUP LOGGING
# ============================================================

# Set up the log file path
log_file_path = r"D:\Users\643870\OneDrive - TMNA\Desktop\KB_Test_Data\Sales\Databricks\agentic_sales_logs.txt"

# Function to write content to notepad (log file)
def write_to_notepad(content: str) -> None:
    with open(log_file_path, "a") as log_file:
        log_file.write(content + "\n\n\n")

# LLM REGISTRY
name_mapping = {
    "dealer_dim": {"KB": "ZL3BRZFBSA", "DS": "JCZXFD8BIZ"},
    "model_attribute_dim": {"KB": "ZL3BRZFBSA", "DS": "OZ1FDCDBDI"},
    "pipeline_summary_fact": {"KB": "ZL3BRZFBSA", "DS": "EQ5BQV1ICN"},
    "sales_stock_summary_fact": {"KB": "ZL3BRZFBSA", "DS": "LPUDY2KEGT"}
}

# LLM instances
_BASE_LLM = BedrockLLM()

INTENT_LLM = _BASE_LLM.bind(
    temperature=0.0,
    max_tokens=400,
).bind_tools([abbreviation_lookup])

RESOLUTION_LLM = _BASE_LLM.bind(
    temperature=0.0,
    max_tokens=600,
)

SQL_LLM = _BASE_LLM.bind(
    temperature=0.0,
    top_p=0.9,
    max_tokens=1500,
)

VALIDATOR_LLM = _BASE_LLM.bind(
    temperature=0.0,
    max_tokens=500,
)

# ============================================================
# UTILS
# ============================================================

def extract_json(text: str) -> dict:
    start = text.find("{")
    end = text.rfind("}")

    if start == -1 or end == -1 or end <= start:
        raise ValueError("No JSON object found in LLM output")

    json_str = text[start:end + 1]
    return json.loads(json_str)

# ============================================================
# 1️⃣ INTENT DECOMPOSITION
# ============================================================

def intent_planner_node(state: Dict[str, Any]) -> Dict[str, Any]:
    last_msg = state["messages"][-1]
    user_msg = last_msg.get("content", "") if isinstance(last_msg, dict) else getattr(last_msg, "content", "")

    messages = [
        SystemMessage(
            content=""" 
You are an intent decomposition engine.

TASK:
- Break the user query into one or more independent analytical intents for semantic search at aws knowledgebase.

RULES:
- NEVER ask questions
- NEVER explain
- NEVER generate SQL
- ALWAYS output intents

OUTPUT (STRICT JSON ONLY):
{
  "intents": [
    "intent 1"
  ]
}
"""
        ),
        user_msg,
    ]
    
    ai_msg = INTENT_LLM.invoke(messages)

    try:
        parsed = extract_json(ai_msg.content)
        intents = parsed.get("intents", [])
        write_to_notepad(f"Intent decomposition result: {intents}")
    except Exception as e:
        write_to_notepad(f"Error during intent decomposition: {e}")
        return {
            "messages": [ai_msg],
            "intents": [],
            "error": str(e),
        }

    return {
        "messages": [ai_msg],
        "intents": intents,
        "user_query":user_msg,
    }

# ============================================================
# 2️⃣ PER-INTENT EXECUTION (DIMENSION AND FACT TABLE LOOKUPS)
# ============================================================

def resolve_and_execute_intents_node(state: Dict[str, Any]) -> Dict[str, Any]:
    # Initialize necessary fields
    dimension_key_info = {}
    fact_key_info = {}
    all_candidates = []
    selected_candidates = []  # Initialize selected candidates list
    hydrated_data = []  # List to store hydrated data for selected serials

    # Only include valid serials (e.g., serials starting with 'Sno_')
    def is_valid_serial(serial: str) -> bool:
        return isinstance(serial, str) and serial.startswith("Sno_")
    
    for intent in state.get("intents", []):
        dimension_tables = []
        for table_name, table_info in name_mapping.items():
            if "dim" in table_name:
                kb_code = table_info["KB"]
                ds_code = table_info["DS"]
                kb_res = table_retrieval_from_kb.invoke({"query": intent, "kb_code": kb_code, "ds_code": ds_code})
                dimension_tables.extend(kb_res.get("table_data", []))

                key_info = table_key_lookup.invoke(table_name)
                dimension_key_info[table_name] = key_info

        if dimension_tables:
            all_candidates.extend(dimension_tables)

        fact_tables = []
        for table_name, table_info in name_mapping.items():
            if "fact" in table_name:
                kb_code = table_info["KB"]
                ds_code = table_info["DS"]
                kb_res = table_retrieval_from_kb.invoke({"query": intent, "kb_code": kb_code, "ds_code": ds_code})
                fact_tables.extend(kb_res.get("table_data", []))

                key_info = table_key_lookup.invoke(table_name)
                fact_key_info[table_name] = key_info

        if fact_tables:
            all_candidates.extend(fact_tables)

        write_to_notepad(f"Intent: {intent}")
        write_to_notepad(f"Dimension Key Info: {dimension_key_info}")
        write_to_notepad(f"Fact Key Info: {fact_key_info}")
        write_to_notepad(f"All Candidate Tables: {all_candidates}")

        # ========================
        # PASS DATA TO LLM FOR SELECTION
        # ========================
        candidate_selection_prompt = [
            SystemMessage(
                content=""" 
                You are a schema selector.

                RULES:
                - Select the relevant tables for the provided intents based on the provided descriptions and keys.
                - Return a list of selected serials (ensure they are valid serial numbers or an empty list).
                - Do not ask any questions.

                OUTPUT (STRICT JSON):
                {
                "selected_serials": ["Sno_1", "Sno_2", ...]
                }
                """
            ),
            HumanMessage(
                content=f"""
Intent:
{intent}

Dimension Tables Keys:
{json.dumps(dimension_key_info, indent=2)}

Fact Tables Keys:
{json.dumps(fact_key_info, indent=2)}

Candidate Tables:
{json.dumps(all_candidates, indent=2)}
"""
            ),
        ]

        # Handling the candidate selection response
        try:
            selection_msg = RESOLUTION_LLM.invoke(candidate_selection_prompt)
            # Try to extract JSON safely
            selection = extract_json(selection_msg.content)
            write_to_notepad(f"Selected Serial Numbers: {selection.get('selected_serials', [])}")
        except Exception as e:
            write_to_notepad(f"Error during candidate selection: {e}")
            selection = {"selected_serials": []}  # Default empty list if error occurs

        selected_serials = selection.get("selected_serials", [])
        
        # Validate selected serials before passing them further
        valid_selected_serials = [serial for serial in selected_serials if is_valid_serial(serial)]
        
        if not valid_selected_serials:
            write_to_notepad(f"No valid serials selected for intent: {intent}")
        
        # Hydration (fetch sales data for valid selected serials)
        hydrated_data_for_intent = candidate_selection_and_schema_hydration(valid_selected_serials)
        hydrated_data.extend(hydrated_data_for_intent)
        write_to_notepad(f"Hydrated Data: {hydrated_data_for_intent}")
        
        # Get descriptions for each selected serial (from the KB)
        serial_descriptions = {}
        for serial in valid_selected_serials:
            # Fetch the description for each serial from KB or data source
            # (Assuming 'kb_res' contains the description related to each serial)
            description = next((item.get("description") for item in all_candidates if item.get("serial_no") == serial), None)
            serial_descriptions[serial] = description
        
        # Update selected candidates with valid selected serials, their hydrated data, and descriptions
        selected_candidates.extend([
            {"serial_no": serial, 
             "hydrated_data": hydrated_data_for_serial, 
             "description": serial_descriptions.get(serial, "No description available")}
            for serial, hydrated_data_for_serial in zip(valid_selected_serials, hydrated_data_for_intent)
        ])

        write_to_notepad(f"Selected Candidates: {selected_candidates}")
    
    # Construct the result dictionary following the State structure
    result_state = {
        "dimension_key_info": dimension_key_info,
        "fact_key_info": fact_key_info,
        "all_candidates": all_candidates,
        "selected_candidates": selected_candidates,
        "hydrated_data": hydrated_data  # Add hydrated data here
    }
    
    return result_state

# ============================================================
# 3️⃣ CANDIDATE SELECTION AND SCHEMA HYDRATION (FETCH SALES DATA FOR SERIAL)
# ============================================================

def candidate_selection_and_schema_hydration(selected_serials: List[str]) -> List[Dict[str, Any]]:
    hydrated_data = []
    
    # Iterate over selected serials
    for serial in selected_serials:
        try:
            # Call the sales_table_lookup function
            res = sales_table_lookup.invoke({"serial_no": serial})
            
            # Check if the response has 'status' and it is 'success'
            if res.get("status") == "success":
                # Append the sales data for the serial
                hydrated_data.append(res["sales_data"])
            else:
                # Log if the response is not successful
                write_to_notepad(f"Failed to hydrate data for serial {serial}. Response: {res}")
        
        except Exception as e:
            # Log any exceptions that occur during hydration
            write_to_notepad(f"Error during hydration for serial {serial}: {e}")
    
    # Log the final hydrated data
    write_to_notepad(f"Hydrated Data for Selected Serial Numbers: {hydrated_data}")
    
    return hydrated_data

# ============================================================
# 4️⃣ SQL GENERATION (OUTSIDE THE INTENT LOOP)
# ============================================================

def sql_generation(state: Dict[str, Any]) -> Dict[str, Any]:
    # Extract the necessary fields from the state
    candidates = state.get("selected_candidates", [])
    dimension_key_info = state.get("dimension_key_info", {})
    fact_key_info = state.get("fact_key_info", {})
    user_query = state.get("user_query", "")
    intents = state.get("intents", [])

    # Write the input data to log before generating SQL
    write_to_notepad(f"SQL Generation Input:")
    write_to_notepad(f"User Query: {user_query}")
    write_to_notepad(f"Identified Intents: {json.dumps(intents, indent=2)}")
    write_to_notepad(f"Candidate Tables: {json.dumps(candidates, indent=2)}")
    write_to_notepad(f"Dimension Key Info: {json.dumps(dimension_key_info, indent=2)}")
    write_to_notepad(f"Fact Key Info: {json.dumps(fact_key_info, indent=2)}")
    
    sql_prompt = [
        SystemMessage(
            content=""" 
Generate a single executable Databricks read-only SELECT SQL query using **only** the provided schemas. 
Ensure the query adheres to Databricks format, with tables specified as `catalogue.schema.table_name`. 
Make sure the joins are accurate based on the provided keys, and utilize only the available information. 
The result must be returned in a strict JSON format as shown below:

{
  "sql_query": "SELECT * FROM some_table WHERE condition = 'value';"
}
"""
        ),
        HumanMessage(
            content=f"""
User Query:
{user_query}

Candidate Tables:
{json.dumps(candidates, indent=2)}

Dimension Key Info:
{json.dumps(dimension_key_info, indent=2)}

Fact Key Info:
{json.dumps(fact_key_info, indent=2)}
"""
        ),
    ]

    # Run the LLM to generate SQL
    sql_msg = SQL_LLM.invoke(sql_prompt)
    generated_sql_json = sql_msg.content.strip()
    print(generated_sql_json)
    

    # Parse the generated SQL inside a JSON using the provided function
    try:
        sql_json = extract_json(generated_sql_json.replace("\n", " ").replace("\t", " ").strip())
        generated_sql = sql_json.get("sql_query", "").strip()
    except ValueError as e:
        write_to_notepad(f"Error extracting SQL from LLM response: {str(e)}")
        generated_sql = ""

    # Log the generated SQL
    write_to_notepad(f"Generated SQL: {generated_sql}")
    
    return {"sql_query": generated_sql}

# ============================================================
# 5️⃣ VALIDATE SQL (AFTER SQL GENERATION)
# ============================================================

def validate_sql(state: Dict[str, Any]) -> Dict[str, Any]:
    # Extract the necessary fields from the state
    user_query = state.get("user_query", "")
    sql_query = state.get("sql_query", "")

    # Prepare the validation prompt with strict JSON format (including failure condition)
    validate_prompt = [
        SystemMessage(content=""" 
Validate and fix SQL if needed. Return ONLY the following in STRICT JSON format:
{
  "status": "passed", 
  "feedback": "SQL is correct and optimized."
}

OR, in case of failure:

{
  "status": "failed", 
  "feedback": "Description of why the SQL is invalid."
}
"""),
        HumanMessage(content=f"User Query:\n{user_query}\n\nGenerated SQL:\n{sql_query}"),
    ]
    
    # Run the LLM to validate the SQL
    val_msg = VALIDATOR_LLM.invoke(validate_prompt)

    # Extract and parse the returned JSON containing validation status and feedback
    try:
        # Ensure the response is in strict JSON format and parse it
        validation_result = extract_json(val_msg.content)

        # Extract the status and feedback from the parsed JSON
        validation_status = validation_result.get("status", "failed")
        feedback = validation_result.get("feedback", "No feedback provided.")
    except ValueError as e:
        write_to_notepad(f"Error extracting validation JSON: {str(e)}")
        validation_status = "failed"
        feedback = "Error during validation."

    # Log the validation result
    write_to_notepad(f"SQL Validation Status: {validation_status}, Feedback: {feedback}")

    # Return the structured result with feedback and status
    return {
        "validation_feedback": feedback,
        "user_query": user_query,
        "generated_sql": sql_query,
        "validation_status": validation_status
    }
