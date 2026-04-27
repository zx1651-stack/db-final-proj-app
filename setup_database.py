from pathlib import Path

from scripts.init_db import main as init_db_main
from scripts.seed_base_data import main as seed_base_data_main
from scripts.check_counts import main as check_counts_main
from scripts.db_utils import get_connection


def run_sql_file(file_path):
    conn = get_connection()
    cursor = conn.cursor()

    sql_text = Path(file_path).read_text(encoding="utf-8")

    current_statement = []
    delimiter = ";"

    for raw_line in sql_text.splitlines():
        line = raw_line.strip()

        if line == "":
            continue

        if line.startswith("--"):
            continue

        if line.upper().startswith("USE "):
            continue

        if line.upper().startswith("DELIMITER "):
            if len(current_statement) > 0:
                statement = "\n".join(current_statement).strip()
                if statement != "":
                    cursor.execute(statement)
                current_statement = []

            delimiter = line.split()[1]
            continue

        current_statement.append(raw_line)

        joined = "\n".join(current_statement).strip()
        if joined.endswith(delimiter):
            statement = joined[:-len(delimiter)].strip()
            if statement != "":
                cursor.execute(statement)
            current_statement = []

    if len(current_statement) > 0:
        statement = "\n".join(current_statement).strip()
        if statement != "":
            cursor.execute(statement)

    conn.commit()
    cursor.close()
    conn.close()


def main():
    print("Step 1: rebuild database schema")
    init_db_main()

    print("Step 2: insert initial seed data")
    seed_base_data_main()

    print("Step 3: install group stored procedure")
    run_sql_file("sql/group_procedures.sql")

    print("Step 4: install account triggers")
    run_sql_file("sql/account_triggers.sql")

    print("Step 5: install transaction triggers")
    run_sql_file("sql/transaction_triggers.sql")

    print("Step 6: check row counts")
    check_counts_main()

    print("Database setup completed successfully.")


if __name__ == "__main__":
    main()
