import os
from pathlib import Path

import pandas as pd


# =========================================================
# 1. DATABASE BACKEND CONFIGURATION
# =========================================================

DB_BACKEND = os.getenv(
    "STARTUP_DB_BACKEND",
    "sqlserver"
).strip().lower()

if DB_BACKEND not in ("sqlserver", "duckdb"):
    raise ValueError(
        "STARTUP_DB_BACKEND must be sqlserver or duckdb"
    )

DB_DRIVER = os.getenv(
    "STARTUP_DB_DRIVER",
    "ODBC Driver 17 for SQL Server"
)

DB_SERVER = os.getenv(
    "STARTUP_DB_SERVER",
    r".\SQLEXPRESS"
)

DB_NAME = os.getenv(
    "STARTUP_DB_NAME",
    "StartupEcoSystemDB"
)

CONN_STR = (
    f"DRIVER={{{DB_DRIVER}}};"
    f"SERVER={DB_SERVER};"
    f"DATABASE={DB_NAME};"
    "Trusted_Connection=yes;"
)

engine = None
CONNECTION_URL = None
DUCKDB_PATH = None


# =========================================================
# 2. SQL SERVER BACKEND
# =========================================================

if DB_BACKEND == "sqlserver":

    from sqlalchemy import create_engine
    from sqlalchemy.engine import URL

    CONNECTION_URL = URL.create(
        "mssql+pyodbc",
        query={"odbc_connect": CONN_STR}
    )

    engine = create_engine(
        CONNECTION_URL,
        pool_size=5,
        max_overflow=5,
        pool_timeout=30,
        pool_recycle=1800,
        pool_pre_ping=True
    )


# =========================================================
# 3. DUCKDB BACKEND
# =========================================================

else:

    import duckdb

    location = os.getenv("STARTUP_DUCKDB_PATH")

    if not location:
        raise ValueError(
            "STARTUP_DUCKDB_PATH is required in DuckDB mode"
        )

    DUCKDB_PATH = Path(location).expanduser().resolve()

    if not DUCKDB_PATH.is_file():
        raise FileNotFoundError(
            f"DuckDB snapshot not found: {DUCKDB_PATH}"
        )


# =========================================================
# 4. DATABASE CONNECTION
# =========================================================

def get_connection():

    if DB_BACKEND == "duckdb":

        return duckdb.connect(
            str(DUCKDB_PATH),
            read_only=True
        )

    return engine.connect()


# =========================================================
# 5. PORTABLE QUERY EXECUTION
# =========================================================

def read_query(query, conn, params=None):

    parameters = tuple(params or ())

    if DB_BACKEND == "duckdb":

        result = conn.execute(query, parameters)

        columns = [
            item[0] for item in result.description
        ]

        rows = result.fetchall()

        return pd.DataFrame.from_records(
            rows,
            columns=columns,
            coerce_float=True
        )

    return pd.read_sql_query(
        query,
        conn,
        params=parameters
    )


# =========================================================
# 6. CONNECTION WARM-UP
# =========================================================

def warm_up_connection():

    with get_connection() as conn:

        if DB_BACKEND == "duckdb":

            conn.execute("SELECT 1").fetchall()

        else:

            conn.exec_driver_sql("SELECT 1").scalar()
