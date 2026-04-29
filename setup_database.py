from scripts.sql_file_utils import execute_sql_file
from scripts.init_db import main as init_db_main
from scripts.seed_base_data import main as seed_base_data_main
from scripts.check_counts import main as check_counts_main
from scripts.db_utils import get_connection
from apply_database_security import main as apply_database_security_main


def run_sql_file(file_path):
    conn = get_connection()
    cursor = conn.cursor()

    execute_sql_file(cursor, file_path)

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

    print("Step 7: apply database-level security")
    apply_database_security_main()

    print("Database setup completed successfully.")


if __name__ == "__main__":
    main()
