from pathlib import Path


def split_sql_statements(sql_text, skip_use=True):
    statements = []
    current_statement = []
    delimiter = ";"

    for raw_line in sql_text.splitlines():
        line = raw_line.strip()

        if line == "":
            continue

        if line.startswith("--"):
            continue

        if skip_use and line.upper().startswith("USE "):
            continue

        if line.upper().startswith("DELIMITER "):
            if len(current_statement) > 0:
                statement = "\n".join(current_statement).strip()
                if statement != "":
                    statements.append(statement)
                current_statement = []

            delimiter = line.split()[1]
            continue

        current_statement.append(raw_line)

        joined = "\n".join(current_statement).strip()
        if joined.endswith(delimiter):
            statement = joined[:-len(delimiter)].strip()
            if statement != "":
                statements.append(statement)
            current_statement = []

    if len(current_statement) > 0:
        statement = "\n".join(current_statement).strip()
        if statement != "":
            statements.append(statement)

    return statements


def read_sql_file(file_path):
    return Path(file_path).read_text(encoding="utf-8")


def execute_sql_file(cursor, file_path):
    sql_text = read_sql_file(file_path)
    statements = split_sql_statements(sql_text)

    for statement in statements:
        cursor.execute(statement)
