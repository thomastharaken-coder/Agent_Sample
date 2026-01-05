import boto3
from typing import List, Dict, Any
import re,json
import pandas as pd



AWS_REGION = "us-west-2"


# ---------------------------------------------------
# 1. Relevance Filtering
# ---------------------------------------------------
def filter_by_score(
    chunks: List[Dict[str, Any]],
    min_score: float
) -> List[Dict[str, Any]]:
    return [c for c in chunks if c.get("score", 0.0) >= min_score]


# ---------------------------------------------------
# 2. Reranking
# ---------------------------------------------------
def rerank(
    chunks: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    return sorted(chunks, key=lambda c: c.get("score", 0.0), reverse=True)

# ---------------------------------------------------
# 5. Logical Indexing
# ---------------------------------------------------

def build_chunk_df(
    chunks: List[Dict[str, Any]]
) -> pd.DataFrame:
    """
    Convert KB chunks into a single deduplicated DataFrame by extracting
    ONLY complete `{ ... }` objects from chunk content.

    Intent:
    - Each `{}` block = one logical business record
    - Extract key-value pairs as columns
    - Ignore free text outside `{}` blocks
    - Deduplicate based on business fields (not score)
    - If duplicates exist, keep the record with the highest score
    """
    # print(chunks)
    # Extract complete JSON-like objects
    obj_re = re.compile(r"\{[\s\S]*?\}")
    kv_re = re.compile(r'"([^"]+)"\s*:\s*"([^"]*)"')

    dedup_index: Dict[tuple, Dict[str, Any]] = {}

    for c in chunks:
        text = c.get("content", "")
        score = c.get("score", 0.0)

        chunk_meta = {
            "score": score,
            "chunk_id": c.get("chunk_id"),
            "x-amz-bedrock-kb-data-source-id": c.get("x-amz-bedrock-kb-data-source-id"),
            "source_uri": c.get("x-amz-bedrock-kb-source-uri"),
        }

        objects = obj_re.findall(text)
        if not objects:
            continue

        for obj in objects:
            record = {k: v for k, v in kv_re.findall(obj)}
            if not record:
                continue

            # 🔑 Dedup key = business fields ONLY
            dedup_key = tuple(sorted(record.items()))

            candidate = {
                **record,
                **chunk_meta
            }

            # Keep highest-score version of same business record
            if dedup_key not in dedup_index:
                dedup_index[dedup_key] = candidate
            else:
                if score > dedup_index[dedup_key]["score"]:
                    dedup_index[dedup_key] = candidate

    return pd.DataFrame(dedup_index.values())

def json_constructor(
    df: pd.DataFrame,
    top_n: int = 3
) -> list[dict]:
    """
    Reconstruct JSON objects for the top-N highest scored records
    from a DataFrame produced by KB extraction.

    Behavior:
    - Treats the entire DataFrame as one logical set (no grouping)
    - Sorts records by score (descending)
    - Selects top N records globally
    - Reconstructs JSON using ONLY fields extracted from `{}` blocks
    - Metadata columns are excluded
    - Returns structured JSON (no printing)

    Args:
        df (pd.DataFrame): DataFrame from KB extraction
        top_n (int): Number of top records to return

    Returns:
        List[Dict[str, Any]]: List of reconstructed JSON records
    """

    if df is None or df.empty:
        return []

    meta_cols = {
        "score",
        "chunk_id",
        "source_uri",
        "x-amz-bedrock-kb-data-source-id"
    }

    top_df = (
        df
        .sort_values(by="score", ascending=False)
        .head(top_n)
    )

    records = []
    for _, row in top_df.iterrows():
        record = {
            col: row[col]
            for col in df.columns
            if col not in meta_cols and pd.notna(row[col])
        }
        records.append(record)
    
    # print("json returned: ",len(records))

    return records


def retrieve_from_kb(
    query: str,
    top_k: int = 30,
    data_source_id: str | None = None,
    KB_ID: str | None = None,
) -> List[Dict[str, Any]]:
    """
    Raw retrieval from Bedrock Knowledge Base with optional
    server-side filtering by data source.
    """
    client = boto3.client(
        "bedrock-agent-runtime",
        region_name=AWS_REGION
    )

    vector_cfg = {
        "numberOfResults": top_k
    }

    if data_source_id:
        vector_cfg["filter"] = {
            "equals": {
                "key": "x-amz-bedrock-kb-data-source-id",
                "value": data_source_id
            }
        }

    response = client.retrieve(
        knowledgeBaseId=KB_ID,
        retrievalQuery={"text": query},
        retrievalConfiguration={
            "vectorSearchConfiguration": vector_cfg
        }
    )

    chunks = []

    for r in response.get("retrievalResults", []):
        chunks.append({
            "content": r.get("content", {}).get("text", ""),
            "score": r.get("score", 0.0),
            "chunk_id": r.get("metadata", {}).get("x-amz-bedrock-kb-chunk-id"),
            **r.get("metadata", {})
        })
    # print("Chunks returned: ",len(chunks))
    return chunks


def retrieve_to_dfs(
    query: str,
    top_k: int = 40,
    min_score: float = 0.3,
    data_source_id: str | None = None,
    KB_ID: str | None = None
) -> Dict[str, pd.DataFrame]:
    """
    Execute KB retrieval and transform results into structured DataFrames.
    """

    # ---- Retrieve (WITH metadata filter) ----
    chunks_raw = retrieve_from_kb(
        query=query,
        top_k=top_k,
        data_source_id=data_source_id,
        KB_ID=KB_ID   
    )


    if not chunks_raw:
        return {}

    # ---- Score filter ----
    chunks_score = filter_by_score(chunks_raw, min_score=min_score)
    if not chunks_score:
        return {}

    # ---- Rerank ----
    chunks_reranked = rerank(chunks_score)

    # ---- Structured extraction → DataFrames ----
    chunk_type_df = build_chunk_df(chunks_reranked)


    return chunk_type_df

def kb_query_to_json(
    query: str,
    KB_ID: str | None = None,
    data_source_id: str | None = None
) -> list[dict]:
    """
    Thin wrapper over retrieve_to_dfs().
    Returns reconstructed JSON only.
    """

    # Fixed inside code (as requested)
    TOP_K = 20
    MIN_SCORE = 0.3
    TOP_N = 20

    df = retrieve_to_dfs(
        query=query,
        top_k=TOP_K,
        min_score=MIN_SCORE,
        KB_ID=KB_ID,
        data_source_id=data_source_id
    )

    if df is None or df.empty:
        return []

    return json_constructor(df, top_n=TOP_N)



if __name__ == "__main__":
    query = "vehicle data"
    # KB_ID = "U5GL9DVQW5"
    # data_source_id1 = "FWRKCVNQHV"
    # data_source_id2 = "S0ZZPRZTOQ"
    KB_ID = "ZL3BRZFBSA"
    data_source_id1 = "DWPGXTMYZH"
    data_source_id2 = "UUAHKUJGHV"

    result = kb_query_to_json(query,KB_ID,data_source_id2)

    print(json.dumps(result, indent=2))