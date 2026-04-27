import mysql.connector
from scripts.db_config import DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME


def get_connection():
    conn = mysql.connector.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME
    )
    return conn


def get_next_id(cursor, table_name, id_column):
    sql = "SELECT COALESCE(MAX(" + id_column + "), 0) + 1 FROM " + table_name
    cursor.execute(sql)
    row = cursor.fetchone()
    return row[0]