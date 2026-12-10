import json
import re
from typing import Any, List, Optional
import pandas as pd
import pg8000.dbapi

INT_COLUMNS = {
    "empresa",
    "branch_code",
    "invoice_code",
    "invoice_sequence",
    "operation_code",
    "terminal_code",
    "person_code",
    "shipping_company_code",
    "seller_code",
    "category_code",
    "classification_code",
    "grid_code",
}

NUMERIC_SUFFIXES = ("_value", "_quantity", "_percentage", "_weight")


def to_snake_case(name: str) -> str:
    s1 = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name.strip())
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s1).lower()


def infer_pg_type(col: str, dtype: Any) -> str:
    if col in INT_COLUMNS:
        return "BIGINT"
    if col == "quantity" or col.endswith(NUMERIC_SUFFIXES):
        return "NUMERIC(18, 4)"
    if "bool" in str(dtype):
        return "BOOLEAN"
    return "TEXT"


def normalize_value(val: Any, pg_type: str) -> Any:
    if val is None or pd.isna(val):
        return None
    if pg_type == "BIGINT":
        return int(float(val))
    if pg_type.startswith("NUMERIC"):
        return float(val)
    if pg_type == "BOOLEAN":
        return bool(val)
    if isinstance(val, (dict, list)):
        return json.dumps(val, ensure_ascii=False)
    if isinstance(val, float) and val.is_integer():
        return str(int(val))
    return str(val)


def save_dataframe(
    conn: pg8000.dbapi.Connection,
    df_raw: pd.DataFrame,
    table_name: str,
    mode: str = "truncate",
    keys: Optional[List[str]] = None,
) -> int:
    if df_raw.empty:
        return 0

    df = df_raw.copy()
    df.columns = [to_snake_case(c) for c in df.columns]
    col_types = {col: infer_pg_type(col, df[col].dtype) for col in df.columns}

    cur = conn.cursor()
    try:
        ddl_cols = [f'"{col}" {col_types[col]}' for col in df.columns]
        ddl_cols.append("sync_updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP")

        cur.execute(f"""
            CREATE TABLE IF NOT EXISTS "{table_name}" (
                {", ".join(ddl_cols)}
            );
        """)
        for col, pg_type in col_types.items():
            cur.execute(f'ALTER TABLE "{table_name}" ADD COLUMN IF NOT EXISTS "{col}" {pg_type};')

        if mode == "truncate":
            cur.execute(f'TRUNCATE TABLE "{table_name}";')
        elif mode == "keys" and keys:
            snake_keys = [to_snake_case(k) for k in keys]
            if all(k in df.columns for k in snake_keys):
                unique_keys = [
                    tuple(normalize_value(row[k], col_types[k]) for k in snake_keys)
                    for row in df[snake_keys].dropna().drop_duplicates().to_dict(orient="records")
                ]
                cols_tuple = ", ".join(f'"{k}"' for k in snake_keys)
                row_ph = f"({', '.join(['%s'] * len(snake_keys))})"

                for i in range(0, len(unique_keys), 500):
                    batch = unique_keys[i : i + 500]
                    in_clause = ", ".join([row_ph] * len(batch))
                    params = [v for tup in batch for v in tup]
                    cur.execute(
                        f'DELETE FROM "{table_name}" WHERE ({cols_tuple}) IN ({in_clause});',
                        params,
                    )

        rows = [
            tuple(normalize_value(row[col], col_types[col]) for col in df.columns)
            for row in df.to_dict(orient="records")
        ]
        cols_sql = ", ".join(f'"{c}"' for c in df.columns)
        placeholders = ", ".join(["%s"] * len(df.columns))
        cur.executemany(
            f'INSERT INTO "{table_name}" ({cols_sql}) VALUES ({placeholders});',
            rows,
        )
        return len(rows)
    finally:
        cur.close()