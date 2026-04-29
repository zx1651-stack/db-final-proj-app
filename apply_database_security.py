import mysql.connector
from pathlib import Path

from scripts.db_config import DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME
from scripts.sql_file_utils import split_sql_statements


def execute_optional(cursor, sql, ignored_error_numbers):
    try:
        cursor.execute(sql)
    except mysql.connector.Error as error:
        if error.errno not in ignored_error_numbers:
            raise
        print("Ignored optional SQL error:", error.msg)


def main():
    conn = mysql.connector.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
    )
    cursor = conn.cursor()

    security_path = Path(__file__).resolve().parent / "sql" / "security.sql"
    sql_text = security_path.read_text(encoding="utf-8")
    sql_text = sql_text.replace("milestone3_db", DB_NAME)
    statements = split_sql_statements(sql_text)

    print("Applying database-level security to database:", DB_NAME)

    for statement in statements:
        upper_statement = statement.upper()
        if upper_statement.startswith("REVOKE "):
            execute_optional(cursor, statement, [1141])
        else:
            cursor.execute(statement)

    print("finance_app grants:")
    cursor.execute("SHOW GRANTS FOR 'finance_app'@'%'")
    for row in cursor.fetchall():
        print(row[0])

    print("finance_readonly grants:")
    cursor.execute("SHOW GRANTS FOR 'finance_readonly'@'%'")
    for row in cursor.fetchall():
        print(row[0])

    conn.commit()
    cursor.close()
    conn.close()

    print("Database-level security applied successfully.")


if __name__ == "__main__":
    main()


