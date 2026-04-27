from scripts.db_utils import get_connection
from scripts.account_info_tools import get_account_info_data, compute_group_values, format_money


def fetch_user_transactions(cursor, user_id):
    cursor.execute(
        """
        SELECT DISTINCT
            t.tx_id,
            t.tx_type,
            t.sender_account_id,
            t.receiver_account_id,
            t.sender_country_name,
            t.receiver_country_name,
            t.currency_code,
            t.amount,
            t.exchange_rate_to_base_at_tx,
            t.timestamp,
            t.geo_fixed_fee_in_base,
            t.volume_fee_rate,
            t.outgoing_tax_rate,
            t.incoming_tax_rate,
            t.total_tax_deduction,
            t.total_fee_deduction
        FROM Transactions t
        LEFT JOIN Accounts sa
            ON t.sender_account_id = sa.account_id
        LEFT JOIN Accounts ra
            ON t.receiver_account_id = ra.account_id
        WHERE sa.user_id = %s OR ra.user_id = %s
        ORDER BY t.tx_id
        """,
        (user_id, user_id)
    )
    return cursor.fetchall()


def fetch_group_transactions(cursor, owner_group_id):
    cursor.execute(
        """
        SELECT DISTINCT
            t.tx_id,
            t.tx_type,
            t.sender_account_id,
            t.receiver_account_id,
            t.sender_country_name,
            t.receiver_country_name,
            t.currency_code,
            t.amount,
            t.exchange_rate_to_base_at_tx,
            t.timestamp,
            t.geo_fixed_fee_in_base,
            t.volume_fee_rate,
            t.outgoing_tax_rate,
            t.incoming_tax_rate,
            t.total_tax_deduction,
            t.total_fee_deduction
        FROM Transactions t
        LEFT JOIN Accounts sa
            ON t.sender_account_id = sa.account_id
        LEFT JOIN Accounts ra
            ON t.receiver_account_id = ra.account_id
        WHERE sa.owner_group_id = %s OR ra.owner_group_id = %s
        ORDER BY t.tx_id
        """,
        (owner_group_id, owner_group_id)
    )
    return cursor.fetchall()


def print_transaction_rows(tx_rows):
    if len(tx_rows) == 0:
        print("None")
    else:
        i = 0
        while i < len(tx_rows):
            tx = tx_rows[i]
            print(
                "TX ID:",
                tx[0],
                "Type:",
                tx[1],
                "Sender Account:",
                tx[2],
                "Receiver Account:",
                tx[3],
                "Sender Country:",
                tx[4],
                "Receiver Country:",
                tx[5],
                "Currency:",
                tx[6],
                "Amount:",
                format_money(tx[7]),
                "Exchange Rate At TX:",
                tx[8],
                "Timestamp:",
                tx[9],
                "Geo Fee In Base:",
                format_money(tx[10]),
                "Volume Fee Rate:",
                tx[11],
                "Outgoing Tax Rate:",
                tx[12],
                "Incoming Tax Rate:",
                tx[13],
                "Total Tax Deduction:",
                format_money(tx[14]),
                "Total Fee Deduction:",
                format_money(tx[15])
            )
            i = i + 1


def print_account_status_data(data):
    print("Account ID:", data["account_id"])
    print("Owner:", data["owner_label"])
    print("Country:", data["country_name"])
    print("Currency Code:", data["currency_code"])
    print("Currency Name:", data["currency_name"])
    print("Currency Type:", data["currency_type"])
    print("Balance:", format_money(data["balance"]))
    print("Estimated Value In Base:", format_money(data["estimated_value"]))

    if data["currency_type"] == "GROUP_SHARE":
        if data["cycle_detected"]:
            print("Tree expansion not supported because cross ownership was detected.")
        else:
            print("Underlying Asset Tree:")
            i = 0
            while i < len(data["tree_lines"]):
                print(data["tree_lines"][i])
                i = i + 1


def view_user_info(user_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT user_id, first_name, last_name, total_transaction_volume_in_base
        FROM Users
        WHERE user_id = %s
        """,
        (user_id,)
    )
    row = cursor.fetchone()

    if row is None:
        print("User not found:", user_id)
        cursor.close()
        conn.close()
        return

    cursor.execute(
        """
        SELECT account_id
        FROM Accounts
        WHERE user_id = %s
        ORDER BY account_id
        """,
        (user_id,)
    )
    account_rows = cursor.fetchall()

    account_ids = []
    total_value = 0.0

    i = 0
    while i < len(account_rows):
        account_id = account_rows[i][0]
        account_ids.append(account_id)

        data = get_account_info_data(cursor, account_id)
        if data is not None and data["estimated_value"] is not None:
            total_value = total_value + data["estimated_value"]

        i = i + 1

    tx_rows = fetch_user_transactions(cursor, user_id)

    print("===== USER INFO =====")
    print("User ID:", row[0])
    print("First Name:", row[1])
    print("Last Name:", row[2])
    print("Total Transaction Volume In Base:", format_money(row[3]))
    print("Account Count:", len(account_ids))

    if len(account_ids) == 0:
        print("Owned Account IDs: None")
    else:
        print("Owned Account IDs:", ", ".join(str(x) for x in account_ids))

    print("Estimated Net Asset Value In Base:", format_money(total_value))
    print("Related Transaction Count:", len(tx_rows))
    print("===== END USER INFO =====")

    cursor.close()
    conn.close()


def view_user_history_and_current_status(user_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT user_id, first_name, last_name, total_transaction_volume_in_base
        FROM Users
        WHERE user_id = %s
        """,
        (user_id,)
    )
    user_row = cursor.fetchone()

    if user_row is None:
        print("User not found:", user_id)
        cursor.close()
        conn.close()
        return

    cursor.execute(
        """
        SELECT account_id
        FROM Accounts
        WHERE user_id = %s
        ORDER BY account_id
        """,
        (user_id,)
    )
    account_rows = cursor.fetchall()

    total_value = 0.0

    print("===== USER HISTORY AND CURRENT STATUS =====")
    print("User ID:", user_row[0])
    print("Name:", user_row[1], user_row[2])
    print("Total Transaction Volume In Base:", format_money(user_row[3]))
    print("Current Account Status:")

    if len(account_rows) == 0:
        print("No owned accounts.")
    else:
        i = 0
        while i < len(account_rows):
            account_id = account_rows[i][0]
            data = get_account_info_data(cursor, account_id)
            if data is not None:
                print("----- ACCOUNT STATUS -----")
                print_account_status_data(data)
                if data["estimated_value"] is not None:
                    total_value = total_value + data["estimated_value"]
            i = i + 1

    print("Estimated Net Asset Value In Base:", format_money(total_value))
    print("Related Transactions:")
    print_transaction_rows(fetch_user_transactions(cursor, user_id))
    print("===== END USER HISTORY AND CURRENT STATUS =====")

    cursor.close()
    conn.close()


def view_group_info(owner_group_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT owner_group_id, group_name, stock_currency_code, representative_user_id, total_share, total_transaction_volume_in_base
        FROM Owner_Groups
        WHERE owner_group_id = %s
        """,
        (owner_group_id,)
    )
    row = cursor.fetchone()

    if row is None:
        print("Group not found:", owner_group_id)
        cursor.close()
        conn.close()
        return

    representative_user_id = row[3]

    cursor.execute(
        """
        SELECT first_name, last_name
        FROM Users
        WHERE user_id = %s
        """,
        (representative_user_id,)
    )
    representative_row = cursor.fetchone()

    groups, group_accounts, holdings_by_holder, group_values, per_share_values = compute_group_values(cursor)

    cursor.execute(
        """
        SELECT account_id
        FROM Accounts
        WHERE owner_group_id = %s
        ORDER BY account_id
        """,
        (owner_group_id,)
    )
    account_rows = cursor.fetchall()

    account_ids = []
    i = 0
    while i < len(account_rows):
        account_ids.append(account_rows[i][0])
        i = i + 1

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM Owner_Group_User_Members
        WHERE owner_group_id = %s
        """,
        (owner_group_id,)
    )
    user_member_count = cursor.fetchone()[0]

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM Owner_Group_Group_Members
        WHERE parent_group_id = %s
        """,
        (owner_group_id,)
    )
    group_member_count = cursor.fetchone()[0]

    tx_rows = fetch_group_transactions(cursor, owner_group_id)

    print("===== GROUP INFO =====")
    print("Group ID:", row[0])
    print("Group Name:", row[1])
    print("Stock Currency Code:", row[2])
    print("Representative User ID:", representative_user_id)
    if representative_row is None:
        print("Representative Name: N/A")
    else:
        print("Representative Name:", representative_row[0], representative_row[1])
    print("Total Share:", format_money(row[4]))
    print("Total Transaction Volume In Base:", format_money(row[5]))
    print("Account Count:", len(account_ids))

    if len(account_ids) == 0:
        print("Owned Account IDs: None")
    else:
        print("Owned Account IDs:", ", ".join(str(x) for x in account_ids))

    print("First-Level User Member Count:", user_member_count)
    print("First-Level Group Member Count:", group_member_count)
    print("Estimated Net Asset Value In Base:", format_money(group_values[owner_group_id]))
    print("Related Transaction Count:", len(tx_rows))
    print("===== END GROUP INFO =====")

    cursor.close()
    conn.close()


def view_group_history_and_current_status(owner_group_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT owner_group_id, group_name, stock_currency_code, representative_user_id, total_share, total_transaction_volume_in_base
        FROM Owner_Groups
        WHERE owner_group_id = %s
        """,
        (owner_group_id,)
    )
    group_row = cursor.fetchone()

    if group_row is None:
        print("Group not found:", owner_group_id)
        cursor.close()
        conn.close()
        return

    groups, group_accounts, holdings_by_holder, group_values, per_share_values = compute_group_values(cursor)

    cursor.execute(
        """
        SELECT account_id
        FROM Accounts
        WHERE owner_group_id = %s
        ORDER BY account_id
        """,
        (owner_group_id,)
    )
    account_rows = cursor.fetchall()

    print("===== GROUP HISTORY AND CURRENT STATUS =====")
    print("Group ID:", group_row[0])
    print("Group Name:", group_row[1])
    print("Stock Currency Code:", group_row[2])
    print("Representative User ID:", group_row[3])
    print("Total Share:", format_money(group_row[4]))
    print("Total Transaction Volume In Base:", format_money(group_row[5]))
    print("Estimated Group Value In Base:", format_money(group_values[owner_group_id]))
    print("Current Account Status:")

    if len(account_rows) == 0:
        print("No owned accounts.")
    else:
        i = 0
        while i < len(account_rows):
            account_id = account_rows[i][0]
            data = get_account_info_data(cursor, account_id)
            if data is not None:
                print("----- ACCOUNT STATUS -----")
                print_account_status_data(data)
            i = i + 1

    print("Related Transactions:")
    print_transaction_rows(fetch_group_transactions(cursor, owner_group_id))
    print("===== END GROUP HISTORY AND CURRENT STATUS =====")

    cursor.close()
    conn.close()
