import mysql.connector
from pathlib import Path
from scripts.db_config import DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME


def split_sql_statements(sql_text: str):
    parts = sql_text.split(";")
    statements = []

    for part in parts:
        statement = part.strip()
        if statement != "":
            statements.append(statement)

    return statements


def main():
    conn = mysql.connector.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD
    )

    cursor = conn.cursor()
    cursor.execute("CREATE DATABASE IF NOT EXISTS " + DB_NAME)
    cursor.execute("USE " + DB_NAME)

    schema_path = Path(__file__).resolve().parent.parent / "sql" / "schema.sql"
    sql_text = schema_path.read_text(encoding="utf-8")
    statements = split_sql_statements(sql_text)

    for statement in statements:
        upper_statement = statement.upper()
        if not upper_statement.startswith("DROP DATABASE"):
            if not upper_statement.startswith("CREATE DATABASE"):
                if not upper_statement.startswith("USE "):
                    cursor.execute(statement)

    conn.commit()

    print("Database schema created successfully.")

    cursor.close()
    conn.close()


if __name__ == "__main__":
    main()
