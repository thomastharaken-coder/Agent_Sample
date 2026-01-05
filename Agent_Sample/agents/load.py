import pandas as pd
import boto3
from io import BytesIO, StringIO
from typing import Dict
import os

# ---------------------------------------------------------
# FIXED S3 BUCKET NAME
# ---------------------------------------------------------
DATA_BUCKET = "gaian-nonprod-usw2-app1-data"

s3 = boto3.client("s3")

import pandas as pd
from io import BytesIO

def read_shortforms_file() -> dict:
    """
    Safely reads Shortforms/short_forms.xlsx from S3.

    Returns:
        {"status": "success", "df": <pandas.DataFrame>}
        OR
        {"status": "error", "message": "..."}
    """

    SUBFOLDER = "Shortforms"
    FILENAME = "short_forms.xlsx"
    key = f"{SUBFOLDER}/{FILENAME}"

    try:
        try:
            obj = s3.get_object(Bucket=DATA_BUCKET, Key=key)
        except Exception as e:
            return {
                "status": "error",
                "message": f"S3 read failed: {str(e)}"
            }

        raw = obj["Body"].read()
        df = pd.read_excel(BytesIO(raw))

        return {
            "status": "success",
            "df": df
        }

    except Exception as e:
        return {
            "status": "error",
            "message": f"Unexpected read error: {str(e)}"
        }

def read_schema_file() -> dict:
    """
    Safely reads Shortforms/short_forms.xlsx from S3.

    Returns:
        {"status": "success", "df": <pandas.DataFrame>}
        OR
        {"status": "error", "message": "..."}
    """

    SUBFOLDER = "Schema"
    FILENAME = "Table_Data.xlsx"
    key = f"{SUBFOLDER}/{FILENAME}"

    try:
        try:
            obj = s3.get_object(Bucket=DATA_BUCKET, Key=key)
        except Exception as e:
            return {
                "status": "error",
                "message": f"S3 read failed: {str(e)}"
            }

        raw = obj["Body"].read()
        df = pd.read_excel(BytesIO(raw))

        return {
            "status": "success",
            "df": df
        }

    except Exception as e:
        return {
            "status": "error",
            "message": f"Unexpected read error: {str(e)}"
        }



if __name__ == "__main__":
    
    result = read_schema_file()

    if result["status"] == "success":
        print("File read successfully!")
        print("DataFrame:")
        print(result["df"])
    else:
        print(f"Error: {result['message']}")