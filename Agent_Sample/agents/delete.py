from load import read_schema_file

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

        # Debug: Print filtered data
        print(f"[DEBUG] Filtered Data for {table_name}:")
        print(table_data)

        if table_data.empty:
            return {
                "status": "not_found",
                "primary_keys": {},
                "foreign_keys": {}
            }

        # Step 5: Separate primary and foreign key info by filtering them
        primary_keys = table_data[table_data['is_primary_key'] == True]
        foreign_keys = table_data[table_data['is_foreign_key'] == True]

        # Debug: Print primary and foreign key data
        print(f"[DEBUG] Primary Keys for {table_name}:")
        print(primary_keys)
        print(f"[DEBUG] Foreign Keys for {table_name}:")
        print(foreign_keys)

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
