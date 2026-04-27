from datetime import datetime

from scripts.db_utils import get_connection, get_next_id

from scripts.db_utils import get_connection, get_next_id


def create_account(currency_code, country_name, user_id=None, owner_group_id=None):
    conn = get_connection()
    cursor = conn.cursor()

    if (user_id is None and owner_group_id is None) or (user_id is not None and owner_group_id is not None):
        cursor.close()
        conn.close()
        raise ValueError("Account must belong to exactly one owner.")

    if user_id is not None:
        sql = """
        SELECT user_id
        FROM Users
        WHERE user_id = %s
        """
        cursor.execute(sql, (user_id,))
        row = cursor.fetchone()

        if row is None:
            cursor.close()
            conn.close()
            raise ValueError("User does not exist.")

    if owner_group_id is not None:
        sql = """
        SELECT owner_group_id
        FROM Owner_Groups
        WHERE owner_group_id = %s
        """
        cursor.execute(sql, (owner_group_id,))
        row = cursor.fetchone()

        if row is None:
            cursor.close()
            conn.close()
            raise ValueError("Group does not exist.")

    sql = """
    SELECT currency_code
    FROM Currencies
    WHERE currency_code = %s
    """
    cursor.execute(sql, (currency_code,))
    row = cursor.fetchone()

    if row is None:
        cursor.close()
        conn.close()
        raise ValueError("Currency does not exist.")

    sql = """
    SELECT country_name
    FROM Countries
    WHERE country_name = %s
    """
    cursor.execute(sql, (country_name,))
    row = cursor.fetchone()

    if row is None:
        cursor.close()
        conn.close()
        raise ValueError("Country does not exist.")

    account_id = get_next_id(cursor, "Accounts", "account_id")

    insert_sql = """
    INSERT INTO Accounts (
        account_id,
        user_id,
        owner_group_id,
        currency_code,
        country_name,
        balance
    )
    VALUES (%s, %s, %s, %s, %s, %s)
    """

    cursor.execute(
        insert_sql,
        (
            account_id,
            user_id,
            owner_group_id,
            currency_code,
            country_name,
            0.00
        )
    )
    conn.commit()

    cursor.close()
    conn.close()

    print("Account created:", account_id)
    return account_id


def delete_account(account_id):
    conn = get_connection()
    cursor = conn.cursor()

    sql = """
    SELECT user_id, owner_group_id, balance
    FROM Accounts
    WHERE account_id = %s
    """
    cursor.execute(sql, (account_id,))
    row = cursor.fetchone()

    if row is None:
        cursor.close()
        conn.close()
        print("Account not found:", account_id)
        return False

    user_id = row[0]
    balance = row[2]

    if user_id == 1000:
        cursor.close()
        conn.close()
        print("System bank account cannot be deleted.")
        return False

    if balance != 0:
        cursor.close()
        conn.close()
        print("Account cannot be deleted because balance is not zero.")
        return False

    sql = """
    SELECT COUNT(*)
    FROM Transactions
    WHERE sender_account_id = %s OR receiver_account_id = %s
    """
    cursor.execute(sql, (account_id, account_id))
    tx_count = cursor.fetchone()[0]

    if tx_count > 0:
        cursor.close()
        conn.close()
        print("Account cannot be deleted because transactions reference it.")
        return False

    sql = """
    DELETE FROM Accounts
    WHERE account_id = %s
    """
    cursor.execute(sql, (account_id,))
    conn.commit()

    cursor.close()
    conn.close()

    print("Account deleted:", account_id)
    return True


def list_user_accounts(user_id):
    conn = get_connection()
    cursor = conn.cursor()

    sql = """
    SELECT account_id, currency_code, country_name, balance
    FROM Accounts
    WHERE user_id = %s
    ORDER BY account_id
    """
    cursor.execute(sql, (user_id,))
    rows = cursor.fetchall()

    cursor.close()
    conn.close()

    return rows


def get_user_account_id_by_currency(user_id, currency_code):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT account_id
        FROM Accounts
        WHERE user_id = %s
          AND currency_code = %s
        ORDER BY account_id
        LIMIT 1
        """,
        (user_id, currency_code)
    )
    row = cursor.fetchone()

    cursor.close()
    conn.close()

    if row is None:
        return None

    return row[0]


def set_account_balance(account_id, balance):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        UPDATE Accounts
        SET balance = %s
        WHERE account_id = %s
        """,
        (balance, account_id)
    )

    conn.commit()
    cursor.close()
    conn.close()

    print("Account balance set:", account_id, "->", "{:.2f}".format(balance))


def get_account_currency(account_id):
    conn = get_connection()
    cursor = conn.cursor()

    sql = """
    SELECT currency_code
    FROM Accounts
    WHERE account_id = %s
    """
    cursor.execute(sql, (account_id,))
    row = cursor.fetchone()

    cursor.close()
    conn.close()

    if row is None:
        return None

    return row[0]


def list_receiver_accounts_by_currency(currency_code):
    conn = get_connection()
    cursor = conn.cursor()

    sql = """
    SELECT account_id, user_id, owner_group_id, currency_code, country_name, balance
    FROM Accounts
    WHERE currency_code = %s
    ORDER BY account_id
    """
    cursor.execute(sql, (currency_code,))
    rows = cursor.fetchall()

    cursor.close()
    conn.close()

    return rows


def create_simplest_transaction(sender_account_id, receiver_account_id, currency_code, amount, timestamp=None):
    conn = get_connection()
    cursor = conn.cursor()

    tx_id = get_next_id(cursor, "Transactions", "tx_id")

    if timestamp is None:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    insert_sql = """
    INSERT INTO Transactions (
        tx_id,
        tx_type,
        sender_account_id,
        receiver_account_id,
        sender_country_name,
        receiver_country_name,
        currency_code,
        amount,
        exchange_rate_to_base_at_tx,
        timestamp,
        geo_fixed_fee_in_base,
        volume_fee_rate,
        outgoing_tax_rate,
        incoming_tax_rate,
        total_tax_deduction,
        total_fee_deduction
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """

    cursor.execute(
        insert_sql,
        (
            tx_id,
            "TRANSFER",
            sender_account_id,
            receiver_account_id,
            None,
            None,
            currency_code,
            amount,
            0.000000,
            timestamp,
            0.00,
            0.000000,
            0.000000,
            0.000000,
            0.00,
            0.00
        )
    )
    conn.commit()

    cursor.close()
    conn.close()

    print("Simplest transaction created:", tx_id)
    return tx_id


def submit_transfer(sender_account_id, receiver_account_id, amount, timestamp=None):
    currency_code = get_account_currency(sender_account_id)

    if currency_code is None:
        print("Sender account not found:", sender_account_id)
        return None

    return create_simplest_transaction(sender_account_id, receiver_account_id, currency_code, amount, timestamp)


def create_issuance_transaction(receiver_account_id, currency_code, amount, timestamp=None):
    conn = get_connection()
    cursor = conn.cursor()

    tx_id = get_next_id(cursor, "Transactions", "tx_id")

    if timestamp is None:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    insert_sql = """
    INSERT INTO Transactions (
        tx_id,
        tx_type,
        sender_account_id,
        receiver_account_id,
        sender_country_name,
        receiver_country_name,
        currency_code,
        amount,
        exchange_rate_to_base_at_tx,
        timestamp,
        geo_fixed_fee_in_base,
        volume_fee_rate,
        outgoing_tax_rate,
        incoming_tax_rate,
        total_tax_deduction,
        total_fee_deduction
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """

    cursor.execute(
        insert_sql,
        (
            tx_id,
            "ISSUANCE",
            None,
            receiver_account_id,
            None,
            None,
            currency_code,
            amount,
            0.000000,
            timestamp,
            0.00,
            0.000000,
            0.000000,
            0.000000,
            0.00,
            0.00
        )
    )
    conn.commit()

    cursor.close()
    conn.close()

    print("Issuance transaction created:", tx_id)
    return tx_id


def create_burn_transaction(sender_account_id, currency_code, amount, timestamp=None):
    conn = get_connection()
    cursor = conn.cursor()

    tx_id = get_next_id(cursor, "Transactions", "tx_id")

    if timestamp is None:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    insert_sql = """
    INSERT INTO Transactions (
        tx_id,
        tx_type,
        sender_account_id,
        receiver_account_id,
        sender_country_name,
        receiver_country_name,
        currency_code,
        amount,
        exchange_rate_to_base_at_tx,
        timestamp,
        geo_fixed_fee_in_base,
        volume_fee_rate,
        outgoing_tax_rate,
        incoming_tax_rate,
        total_tax_deduction,
        total_fee_deduction
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """

    cursor.execute(
        insert_sql,
        (
            tx_id,
            "BURN",
            sender_account_id,
            None,
            None,
            None,
            currency_code,
            amount,
            0.000000,
            timestamp,
            0.00,
            0.000000,
            0.000000,
            0.000000,
            0.00,
            0.00
        )
    )
    conn.commit()

    cursor.close()
    conn.close()

    print("Burn transaction created:", tx_id)
    return tx_id


def list_account_transactions(account_id):
    conn = get_connection()
    cursor = conn.cursor()

    sql = """
    SELECT
        tx_id,
        tx_type,
        sender_account_id,
        receiver_account_id,
        sender_country_name,
        receiver_country_name,
        currency_code,
        amount,
        exchange_rate_to_base_at_tx,
        timestamp,
        geo_fixed_fee_in_base,
        volume_fee_rate,
        outgoing_tax_rate,
        incoming_tax_rate,
        total_tax_deduction,
        total_fee_deduction
    FROM Transactions
    WHERE sender_account_id = %s OR receiver_account_id = %s
    ORDER BY tx_id
    """
    cursor.execute(sql, (account_id, account_id))
    rows = cursor.fetchall()

    cursor.close()
    conn.close()

    return rows


def list_all_transactions():
    conn = get_connection()
    cursor = conn.cursor()

    sql = """
    SELECT
        tx_id,
        tx_type,
        sender_account_id,
        receiver_account_id,
        sender_country_name,
        receiver_country_name,
        currency_code,
        amount,
        exchange_rate_to_base_at_tx,
        timestamp,
        geo_fixed_fee_in_base,
        volume_fee_rate,
        outgoing_tax_rate,
        incoming_tax_rate,
        total_tax_deduction,
        total_fee_deduction
    FROM Transactions
    ORDER BY tx_id
    """
    cursor.execute(sql)
    rows = cursor.fetchall()

    cursor.close()
    conn.close()

    return rows
