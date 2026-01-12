
# import mysql.connector

# def get_db_connection():
#     return mysql.connector.connect(
#         host="localhost",
#         user="root",            # phpMyAdmin user
#         password="",            # your MySQL password
#         database="yumbot",    # EXACT same name as in SQL
#         port=3306
#     )



import psycopg2
from psycopg2 import OperationalError
import os
from pathlib import Path

def get_db_connection():
    try:
        connection = psycopg2.connect(
            host="localhost",     # default
            port="5432",          # default PostgreSQL port
            database="yumbot",  # or your DB name
            user="postgres",      # default user
            password="root"   # password you set during install
        )

        print("Connected to PostgreSQL (localhost)")
        return connection

    except OperationalError as e:
        print("PostgreSQL connection failed:", e)
        return None


def init_db():
    """Ensure required tables exist by running the SQL schema file.

    This reads `schema_postgres.sql` from the project root and executes
    each statement if the DB connection is available.
    """
    conn = get_db_connection()
    if not conn:
        print("init_db: no DB connection available, skipping schema init.")
        return

    schema_path = Path(__file__).resolve().parents[1] / "schema_postgres.sql"
    if not schema_path.exists():
        print(f"Schema file not found at: {schema_path}")
        conn.close()
        return

    try:
        sql = schema_path.read_text(encoding="utf-8")
        cursor = conn.cursor()

        # Split on semicolon and execute statements individually
        statements = [s.strip() for s in sql.split(";") if s.strip()]
        for stmt in statements:
            try:
                cursor.execute(stmt)
            except Exception as e:
                # Log and continue with other statements
                print(f"Failed to execute statement: {e}")

        conn.commit()
        cursor.close()
        print("Database schema ensured (tables created if missing)")

    except Exception as e:
        print("Error while initializing DB schema:", e)
    finally:
        try:
            conn.close()
        except Exception:
            pass
