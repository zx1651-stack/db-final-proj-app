from scripts.db_utils import get_connection
from scripts.transaction_tools import create_account
from scripts.transaction_tools import create_issuance_transaction


def create_group(group_name, representative_user_id=1000):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.callproc(
        "sp_create_group",
        [group_name, representative_user_id]
    )

    result_group_id = None
    result_status = None

    for result in cursor.stored_results():
        row = result.fetchone()
        if row is not None:
            result_group_id = row[0]
            result_status = row[1]

    conn.commit()

    cursor.close()
    conn.close()

    if result_status == "GROUP_ALREADY_EXISTS":
        print("Group already exists:", result_group_id)
        return result_group_id

    if result_status == "REPRESENTATIVE_USER_NOT_FOUND":
        print("Representative user not found:", representative_user_id)
        return None

    if result_status == "GROUP_CREATED":
        print("Group created:", result_group_id)
        return result_group_id

    print("Group create failed.")
    return None


def get_group_stock_currency_code(owner_group_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT stock_currency_code
        FROM Owner_Groups
        WHERE owner_group_id = %s
        """,
        (owner_group_id,)
    )
    row = cursor.fetchone()

    cursor.close()
    conn.close()

    if row is None:
        return None

    return row[0]


def create_group_for_user(user_id, group_name, total_share, country_name="United States"):
    group_id = create_group(group_name, user_id)

    if group_id is None:
        return None

    stock_currency_code = get_group_stock_currency_code(group_id)
    account_id = create_account(stock_currency_code, country_name, user_id=user_id)
    create_issuance_transaction(account_id, stock_currency_code, total_share)

    return group_id


def list_represented_groups(user_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT
            g.owner_group_id,
            g.group_name,
            g.stock_currency_code,
            g.total_share,
            m.share_count
        FROM Owner_Groups g
        LEFT JOIN Owner_Group_User_Members m
            ON g.owner_group_id = m.owner_group_id
           AND m.user_id = %s
        WHERE g.representative_user_id = %s
        ORDER BY g.owner_group_id
        """,
        (user_id, user_id)
    )
    rows = cursor.fetchall()

    cursor.close()
    conn.close()

    result = []
    i = 0
    while i < len(rows):
        row = rows[i]
        total_share = float(row[3])
        share_count = row[4]
        if share_count is None:
            share_count = 0
        share_count = float(share_count)
        ownership_percentage = 0.0
        if total_share > 0:
            ownership_percentage = share_count / total_share * 100
        result.append((row[0], row[1], row[2], row[3], share_count, ownership_percentage))
        i = i + 1

    return result


def list_member_groups(user_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT
            g.owner_group_id,
            g.group_name,
            g.stock_currency_code,
            g.total_share,
            m.share_count
        FROM Owner_Group_User_Members m
        JOIN Owner_Groups g
            ON m.owner_group_id = g.owner_group_id
        WHERE m.user_id = %s
          AND g.representative_user_id <> %s
        ORDER BY g.owner_group_id
        """,
        (user_id, user_id)
    )
    rows = cursor.fetchall()

    cursor.close()
    conn.close()

    result = []
    i = 0
    while i < len(rows):
        row = rows[i]
        total_share = float(row[3])
        share_count = float(row[4])
        ownership_percentage = 0.0
        if total_share > 0:
            ownership_percentage = share_count / total_share * 100
        result.append((row[0], row[1], row[2], row[3], share_count, ownership_percentage))
        i = i + 1

    return result


def list_group_accounts(owner_group_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT account_id, currency_code, country_name, balance
        FROM Accounts
        WHERE owner_group_id = %s
        ORDER BY account_id
        """,
        (owner_group_id,)
    )
    rows = cursor.fetchall()

    cursor.close()
    conn.close()

    return rows


def list_group_user_members(owner_group_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT
            u.user_id,
            u.first_name,
            u.last_name,
            m.share_count,
            g.total_share
        FROM Owner_Group_User_Members m
        JOIN Users u
            ON m.user_id = u.user_id
        JOIN Owner_Groups g
            ON m.owner_group_id = g.owner_group_id
        WHERE m.owner_group_id = %s
        ORDER BY u.user_id
        """,
        (owner_group_id,)
    )
    rows = cursor.fetchall()

    cursor.close()
    conn.close()

    result = []
    i = 0
    while i < len(rows):
        row = rows[i]
        share_count = float(row[3])
        total_share = float(row[4])
        ownership_percentage = 0.0
        if total_share > 0:
            ownership_percentage = share_count / total_share * 100
        result.append((row[0], row[1], row[2], row[3], ownership_percentage))
        i = i + 1

    return result


def list_group_group_members(owner_group_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT
            child.owner_group_id,
            child.group_name,
            m.share_count,
            parent.total_share
        FROM Owner_Group_Group_Members m
        JOIN Owner_Groups child
            ON m.member_group_id = child.owner_group_id
        JOIN Owner_Groups parent
            ON m.parent_group_id = parent.owner_group_id
        WHERE m.parent_group_id = %s
        ORDER BY child.owner_group_id
        """,
        (owner_group_id,)
    )
    rows = cursor.fetchall()

    cursor.close()
    conn.close()

    result = []
    i = 0
    while i < len(rows):
        row = rows[i]
        share_count = float(row[2])
        total_share = float(row[3])
        ownership_percentage = 0.0
        if total_share > 0:
            ownership_percentage = share_count / total_share * 100
        result.append((row[0], row[1], row[2], ownership_percentage))
        i = i + 1

    return result
