import pandas as pd
from databricks import sql
import os

from config import (
    BASE_DIR,
    ACCESS_TOKEN,
    CATALOG,
    SCHEMA,
    ALL_TABLES,
    MD_FOLDER,
    SERVER_HOSTNAME,
    HTTP_PATH,
)

# =====================================================
# CONFIG
# =====================================================

MD_DIR = os.path.join(BASE_DIR, MD_FOLDER)


os.makedirs(MD_DIR, exist_ok=True)



# =====================================================
# CONNECT TO DATABRICKS
# =====================================================
connection = sql.connect(
    server_hostname=SERVER_HOSTNAME,
    http_path=HTTP_PATH,
    access_token=ACCESS_TOKEN,
)

print("Connected to Databricks")

# =====================================================
# STEP 1: COLUMN STATS PER TABLE
# =====================================================
def infer_table_columns(conn, catalog, schema, table):
    total_rows = pd.read_sql(
        f"SELECT COUNT(*) AS cnt FROM {catalog}.{schema}.{table}",
        conn
    ).iloc[0]["cnt"]

    schema_df = pd.read_sql(
        f"DESCRIBE TABLE {catalog}.{schema}.{table}",
        conn
    )

    schema_df = schema_df[
        ~schema_df["col_name"].str.startswith("#", na=False)
    ][["col_name", "data_type"]]

    parts = []
    for _, r in schema_df.iterrows():
        col = r["col_name"]
        dtype = r["data_type"]

        parts.append(f"""
            SELECT
                '{catalog}' AS catalog,
                '{schema}' AS schema,
                '{table}' AS table_name,
                '{col}' AS column_name,
                '{dtype}' AS data_type,
                COUNT(DISTINCT {col}) AS distinct_count,
                COUNT({col}) AS non_null_count
            FROM {catalog}.{schema}.{table}
        """)

    stats_df = pd.read_sql("\nUNION ALL\n".join(parts), conn)
    stats_df["total_rows"] = total_rows
    stats_df["is_unique"] = stats_df["distinct_count"] == total_rows
    stats_df["is_not_null"] = stats_df["non_null_count"] == total_rows

    return stats_df

# =====================================================
# STEP 2: RUN INFERENCE FOR ALL TABLES
# =====================================================
all_stats = []

for table in ALL_TABLES:
    print(f"Inferring table: {table}")
    all_stats.append(
        infer_table_columns(connection, CATALOG, SCHEMA, table)
    )

final_df = pd.concat(all_stats, ignore_index=True)

# =====================================================
# STEP 3: PRIMARY KEY DETECTION
# =====================================================
final_df["is_primary_key"] = (
    final_df["is_unique"] & final_df["is_not_null"]
)

# =====================================================
# STEP 4: FOREIGN KEY + REFERENCES
# =====================================================
final_df["is_foreign_key"] = False
final_df["references"] = None

pk_lookup = final_df[
    final_df["is_primary_key"]
][["catalog", "schema", "table_name", "column_name"]]

pk_map = {}
for _, r in pk_lookup.iterrows():
    pk_map.setdefault(r["column_name"], []).append(
        f"{r['catalog']}.{r['schema']}.{r['table_name']}.{r['column_name']}"
    )

for idx, row in final_df.iterrows():
    col = row["column_name"]
    tbl = row["table_name"]

    if col in pk_map:
        refs = [
            r for r in pk_map[col]
            if not r.endswith(f"{tbl}.{col}")
        ]
        if refs:
            final_df.at[idx, "is_foreign_key"] = True
            final_df.at[idx, "references"] = ", ".join(refs)

# =====================================================
# STEP 5: SAMPLE VALUES
# =====================================================
def sample_table(conn, catalog, schema, table, limit=5):
    return pd.read_sql(
        f"""
        SELECT *
        FROM {catalog}.{schema}.{table}
        ORDER BY RAND()
        LIMIT {limit}
        """,
        conn
    )

sample_map = {}
for table in ALL_TABLES:
    sample_df = sample_table(connection, CATALOG, SCHEMA, table)
    sample_map[table] = {
        c: sample_df[c].dropna().astype(str).tolist()
        for c in sample_df.columns
    }

final_df["sample_values"] = final_df.apply(
    lambda r: sample_map.get(r["table_name"], {}).get(r["column_name"], []),
    axis=1
)

# =====================================================
# STEP 6: WRITE MARKDOWN FILES (ONE PER TABLE)
# =====================================================
for table in ALL_TABLES:
    md_path = os.path.join(MD_DIR, f"{table}.md")
    table_df = final_df[final_df["table_name"] == table]

    with open(md_path, "w", encoding="utf-8") as f:
        f.write(f"# Table: {table}\n\n")
        f.write(
            "| Catalog | Schema | Table | Column | Data Type | PK | FK | References | Sample Values |\n"
        )
        f.write(
            "|--------|--------|-------|--------|-----------|----|----|------------|---------------|\n"
        )

        for _, r in table_df.iterrows():
            f.write(
                f"| {r['catalog']} | {r['schema']} | {r['table_name']} | "
                f"{r['column_name']} | {r['data_type']} | "
                f"{r['is_primary_key']} | {r['is_foreign_key']} | "
                f"{r['references'] or ''} | "
                f"{', '.join(r['sample_values'][:5])} |\n"
            )

    print(f"Generated MD: {md_path}")


# =====================================================
# CLEANUP
# =====================================================
connection.close()
print("\nSchema → MD completed successfully.")
