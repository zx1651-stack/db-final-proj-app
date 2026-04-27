import mysql.connector
from scripts.db_config import DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME


def main():
    conn = mysql.connector.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME
    )

    cursor = conn.cursor()

    tables = [
        "Users",
        "Admins",
        "Currencies",
        "Countries",
        "Owner_Groups",
        "Owner_Group_User_Members",
        "Owner_Group_Group_Members",
        "Accounts",
        "Geo_Fee_Rules",
        "Volume_Tiers",
        "Transactions"
    ]

    for table_name in tables:
        sql = "SELECT COUNT(*) FROM " + table_name
        cursor.execute(sql)
        row = cursor.fetchone()
        print(table_name + ": " + str(row[0]))

    cursor.close()
    conn.close()


if __name__ == "__main__":
    main()
