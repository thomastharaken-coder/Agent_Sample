from typing import List, Dict
from langchain_core.tools import tool
from io import BytesIO
import json

# Import the KB query functions from your other code
from .RAG_Function import kb_query_to_json  
from .load import read_shortforms_file, read_schema_file

# KB_ID = "U5GL9DVQW5"
# data_source_id1 = "FWRKCVNQHV"
# data_source_id2 = "S0ZZPRZTOQ"
KB_ID = "ZL3BRZFBSA"
data_source_id1 = "DWPGXTMYZH"
data_source_id2 = "UUAHKUJGHV"

name_mapping = {
    "dealer_dim": {"KB": "ZL3BRZFBSA", "DS": "JCZXFD8BIZ"},
    "model_attribute_dim": {"KB": "ZL3BRZFBSA", "DS": "OZ1FDCDBDI"},
    "pipeline_summary_fact": {"KB": "ZL3BRZFBSA", "DS": "EQ5BQV1ICN"},
    "sales_stock_summary_fact": {"KB": "ZL3BRZFBSA", "DS": "LPUDY2KEGT"}
}




@tool
def abbreviation_lookup(short_form: str) -> dict:
    """
    PURPOSE: ABBREVIATION LOOKUP.

    Given a single abbreviated token, return the full metadata
    row from short_forms.xlsx as JSON.

    - Matches on column `short_forms`
    - Returns ALL columns dynamically
    - Does not hardcode schema
    - Returns at most one matching row

    Args:
        short_form (str): Abbreviated token (e.g., "MTD", "BZ")

    Returns:
        dict:
        {
            "status": "success",
            "abbreviation_data": { ...full row as JSON... }
        }
        OR
        {
            "status": "not_found",
            "abbreviation_data": {}
        }
    """
    try:
        result = read_shortforms_file()

        if result["status"] != "success":
            return result

        df = result["df"]

        # Normalize comparison (safe)
        match = df[df["short_forms"].astype(str).str.upper() == short_form.upper()]

        if match.empty:
            return {
                "status": "not_found",
                "abbreviation_data": {}
            }

        # Convert the FIRST matching row to JSON dynamically
        row_json = match.iloc[0].to_dict()

        return {
            "status": "success",
            "abbreviation_data": row_json
        }

    except Exception as e:
        return {
            "status": "error",
            "abbreviation_data": {},
            "message": str(e)
        }

@tool
def sales_table_lookup(serial_no: str) -> dict:
    """
    PURPOSE: TABLE LOOKUP.

    Given a serial number, return the full metadata
    row from a sales table as JSON.

    - Matches on the `Serial` column.
    - Returns ALL columns dynamically (no hardcoded schema).
    - Returns at most one matching row.

    Args:
        serial_no (str): Serial number to lookup example: Sno_1.

    Returns:
        dict:
        {
            "status": "success",
            "sales_data": { ...full row as JSON... }
        }
        OR
        {
            "status": "not_found",
            "sales_data": {}
        }
        OR
        {
            "status": "error",
            "sales_data": {},
            "message": "error message"
        }
    """
    try:
        # Step 1: Read the sales schema data
        result = read_schema_file()

        # Step 2: Check if reading the schema was successful
        if result["status"] != "success":
            return result

        # Step 3: Get the dataframe
        df = result["df"]

        # Step 4: Normalize comparison (safe) for serial number lookup
        match = df[df["Serial"].astype(str).str.upper() == serial_no.upper()]

        # Step 5: If no match is found, return "not_found"
        if match.empty:
            return {
                "status": "not_found",
                "sales_data": {}
            }

        # Step 6: Convert the FIRST matching row to JSON dynamically (no hardcoding)
        row_json = match.iloc[0].to_dict()

        # Step 7: Return the result with the matching row data
        return {
            "status": "success",
            "sales_data": row_json
        }

    except Exception as e:
        # Handle unexpected errors
        return {
            "status": "error",
            "sales_data": {},
            "message": str(e)
        }


@tool
def table_retrieval_from_kb2(query: str) -> dict:
    """
    PURPOSE: SCHEMA AND TABLE METADATA RETRIEVAL FOR SQL CONSTRUCTION.

    This tool retrieves table-level metadata from the Knowledge Base (KB) 
    based on the query provided. The result is expected to already be processed 
    and contains the relevant fields: 'Description' and 'Serial'.

    Args:
        query (str): A natural-language search string describing the
                     analytical intent (e.g., "model wise sales by region").

    Returns:
        dict:
            {
                "status": "success",
                "table_data": [
                    {
                        "Description": "Unique identifier for each record",
                        "Serial": "Sno_1"
                    },
                    ...
                ]
            }

    Notes:
        - The output may include rows with metadata (Description and Serial).
        - Precision is achieved during downstream SQL generation, not at retrieval time.
    """
    try:
        # Retrieve KB query results (assumed to be already processed)
        results = kb_query_to_json(
            query=query,
            KB_ID=KB_ID,  # Assuming KB_ID is defined in the context
            data_source_id=data_source_id2  # Assuming data_source_id2 is defined
        )
        
        # If no results, return a structured response indicating no data found
        if not results:
            return {
                "status": "not_found",
                "table_data": []
            }

        # Directly return the results as the table_data (already processed)
        return {
            "status": "success",
            "table_data": results
        }

    except Exception as e:
        return {
            "status": "error",
            "table_data": [],
            "message": str(e)
        }

from typing import Dict, List

@tool
def table_retrieval_from_kb(query: str, kb_code: str, ds_code: str) -> Dict[str, List[Dict[str, str]]]:
    """
    PURPOSE: SCHEMA AND TABLE METADATA RETRIEVAL FOR SQL CONSTRUCTION.

    This tool retrieves table-level metadata from the Knowledge Base (KB) 
    based on the query, KB code, and DS code provided. The result is expected 
    to already be processed and contains the relevant fields: 'Description' and 'Serial'.

    Args:
        query (str): A natural-language search string describing the analytical intent 
                     (e.g., "model wise sales by region").
        kb_code (str): The KB code (e.g., "ZL3BRZFBSA").
        ds_code (str): The Data Source code (e.g., "JCZXFD8BIZ").

    Returns:
        dict:
            {
                "status": "success",
                "table_data": [
                    {
                        "Description": "Unique identifier for each record",
                        "Serial": "Sno_1"
                    },
                    ...
                ]
            }

    Notes:
        - The output includes rows with metadata (Description and Serial).
        - Precision is achieved during downstream SQL generation, not at retrieval time.
    """
    try:
        # Retrieve KB query results (assumed to be already processed)
        results = kb_query_to_json(
            query=query,
            KB_ID=kb_code,  # Using the provided KB code
            data_source_id=ds_code  # Using the provided DS code
        )
        
        # If no results, return a structured response indicating no data found
        if not results:
            return {
                "status": "not_found",
                "table_data": []
            }

        # Directly return the results as the table_data (already processed)
        return {
            "status": "success",
            "table_data": results
        }

    except Exception as e:
        return {
            "status": "error",
            "table_data": [],
            "message": str(e)
        }

@tool
def table_key_lookup(table_name: str) -> dict:
    """
    PURPOSE: TABLE LOOKUP WITH PRIMARY/FOREIGN KEY RELATIONSHIPS.

    Given a table name, return the primary and foreign key metadata in JSON.
    This function filters primary and foreign keys and provides necessary details,
    including references to parent tables for foreign keys, and includes catalogue, schema, and serial information.

    - Filters primary and foreign keys.
    - Returns column names, data types, references, and other necessary key information.
    - Includes catalogue, schema, and serial for context.

    Args:
        table_name (str): The name of the table for which keys need to be fetched.

    Returns:
        dict:
        {
            "status": "success",
            "primary_keys": { ...primary key info... },
            "foreign_keys": { ...foreign key info... }
        }
        OR
        {
            "status": "not_found",
            "primary_keys": {},
            "foreign_keys": {}
        }
        OR
        {
            "status": "error",
            "primary_keys": {},
            "foreign_keys": {},
            "message": "error message"
        }
    """
    try:
        # Step 1: Read the schema data for the provided table_name
        result = read_schema_file()

        # Step 2: Check if reading the schema was successful
        if result["status"] != "success":
            return result

        # Step 3: Get the dataframe
        df = result["df"]

        # Step 4: Filter the dataframe for the given table_name
        table_data = df[df['table_name'] == table_name]

        if table_data.empty:
            return {
                "status": "not_found",
                "primary_keys": {},
                "foreign_keys": {}
            }

        # Step 5: Separate primary and foreign key info by filtering them
        primary_keys = table_data[table_data['is_primary_key'] == True]
        foreign_keys = table_data[table_data['is_foreign_key'] == True]

        # Step 6: Format the result into JSON for primary keys
        primary_keys_json = {
            row['column_name']: {
                "catalogue": row['catalog'],
                "schema": row['schema'],
                "serial": row['Serial'],
                "data_type": row['data_type']
            }
            for _, row in primary_keys.iterrows()
        }

        # Step 7: Format the result into JSON for foreign keys
        foreign_keys_json = {
            row['column_name']: {
                "catalogue": row['catalog'],
                "schema": row['schema'],
                "serial": row['Serial'],
                "references": row['references'],
                "data_type": row['data_type']
            }
            for _, row in foreign_keys.iterrows()
        }

        # Step 8: Return the result with the primary and foreign key info
        return {
            "status": "success",
            "primary_keys": primary_keys_json,
            "foreign_keys": foreign_keys_json
        }

    except Exception as e:
        # Handle unexpected errors
        return {
            "status": "error",
            "primary_keys": {},
            "foreign_keys": {},
            "message": str(e)
        }


# List of tools for LangChain
SALES_TOOLS = [abbreviation_lookup, sales_table_lookup ,table_retrieval_from_kb2,table_key_lookup]

def main():
    # List of tables to test
    table_names = [
        "dealer_dim", 
        "model_attribute_dim", 
        "pipeline_summary_fact", 
        "sales_stock_summary_fact"
    ]
    
    # Loop through each table name
    for table_name in table_names:
        print(f"Testing table: {table_name}\n")
        
        # Call the table_key_lookup function with the table name
        result = table_key_lookup(table_name)
        
        # Print the result
        if result['status'] == 'success':
            print(f"Primary Keys for {table_name}:")
            print(result['primary_keys'])
            
            print(f"\nForeign Keys for {table_name}:")
            print(result['foreign_keys'])
        else:
            print(f"Error: {result.get('message', 'Unknown error')}")
        
        print("\n" + "="*50 + "\n")
        
if __name__ == "__main__":
    main()
