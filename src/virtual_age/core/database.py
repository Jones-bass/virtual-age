import os
from typing import Optional
import pg8000.dbapi
from dotenv import find_dotenv, load_dotenv

load_dotenv(find_dotenv())


def get_connection() -> pg8000.dbapi.Connection:
    return pg8000.dbapi.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.getenv("DB_NAME", "totvs_local"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASS"),
    )


def log_etl_run(
    pipeline: str,
    status: str,
    rows_written: int = 0,
    duration_sec: float = 0.0,
    error_message: Optional[str] = None,
) -> None:
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS totvs_moda_etl_logs (
                id SERIAL PRIMARY KEY,
                pipeline VARCHAR(100) NOT NULL,
                status VARCHAR(20) NOT NULL,
                rows_written INT DEFAULT 0,
                duration_sec NUMERIC(10, 2),
                error_message TEXT,
                executed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        cur.execute(
            """
            INSERT INTO totvs_moda_etl_logs
                (pipeline, status, rows_written, duration_sec, error_message)
            VALUES (%s, %s, %s, %s, %s);
            """,
            (pipeline, status, rows_written, round(duration_sec, 2), error_message),
        )
        conn.commit()
    finally:
        cur.close()
        conn.close()