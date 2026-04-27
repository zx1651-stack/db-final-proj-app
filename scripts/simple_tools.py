import hashlib

from scripts.db_utils import get_connection, get_next_id


def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def create_user(first_name, last_name, password="password123"):
    conn = get_connection()
    cursor = conn.cursor()

    find_sql = """
    SELECT user_id
    FROM Users
    WHERE first_name = %s AND last_name = %s
    """
    cursor.execute(find_sql, (first_name, last_name))
    row = cursor.fetchone()

    if row is not None:
        user_id = row[0]
        print("User already exists:", user_id)
        cursor.close()
        conn.close()
        return user_id

    user_id = get_next_id(cursor, "Users", "user_id")
    password_hash = hash_password(password)

    insert_sql = """
    INSERT INTO Users (
        user_id,
        first_name,
        last_name,
        password_hash,
        total_transaction_volume_in_base
    )
    VALUES (%s, %s, %s, %s, %s)
    """

    cursor.execute(insert_sql, (user_id, first_name, last_name, password_hash, 0.00))
    conn.commit()

    cursor.close()
    conn.close()

    print("User created:", user_id)
    return user_id


def register_user(first_name, last_name, password):
    return create_user(first_name, last_name, password)


def verify_user_login(user_id, password):
    conn = get_connection()
    cursor = conn.cursor()

    sql = """
    SELECT password_hash
    FROM Users
    WHERE user_id = %s
    """
    cursor.execute(sql, (user_id,))
    row = cursor.fetchone()

    cursor.close()
    conn.close()

    if row is None:
        return "USER_NOT_FOUND"

    if row[0] != hash_password(password):
        return "PASSWORD_INCORRECT"

    return "LOGIN_SUCCESS"


def change_user_password(user_id, old_password, new_password):
    login_status = verify_user_login(user_id, old_password)

    if login_status != "LOGIN_SUCCESS":
        return login_status

    conn = get_connection()
    cursor = conn.cursor()

    sql = """
    UPDATE Users
    SET password_hash = %s
    WHERE user_id = %s
    """
    cursor.execute(sql, (hash_password(new_password), user_id))
    conn.commit()

    cursor.close()
    conn.close()

    return "PASSWORD_CHANGED"


def create_admin(admin_id, password):
    conn = get_connection()
    cursor = conn.cursor()

    sql = """
    INSERT INTO Admins (
        admin_id,
        password_hash
    )
    VALUES (%s, %s)
    ON DUPLICATE KEY UPDATE
        password_hash = VALUES(password_hash)
    """
    cursor.execute(sql, (admin_id, hash_password(password)))
    conn.commit()

    cursor.close()
    conn.close()

    print("Admin saved:", admin_id)
    return admin_id


def verify_admin_login(admin_id, password):
    conn = get_connection()
    cursor = conn.cursor()

    sql = """
    SELECT password_hash
    FROM Admins
    WHERE admin_id = %s
    """
    cursor.execute(sql, (admin_id,))
    row = cursor.fetchone()

    cursor.close()
    conn.close()

    if row is None:
        return "ADMIN_NOT_FOUND"

    if row[0] != hash_password(password):
        return "PASSWORD_INCORRECT"

    return "LOGIN_SUCCESS"


def delete_user(user_id):
    conn = get_connection()
    cursor = conn.cursor()

    if user_id == 1000:
        print("System bank user cannot be deleted.")
        cursor.close()
        conn.close()
        return False

    check_user_sql = """
    SELECT user_id
    FROM Users
    WHERE user_id = %s
    """
    cursor.execute(check_user_sql, (user_id,))
    user_row = cursor.fetchone()

    if user_row is None:
        print("User not found:", user_id)
        cursor.close()
        conn.close()
        return False

    check_accounts_sql = """
    SELECT COUNT(*)
    FROM Accounts
    WHERE user_id = %s
    """
    cursor.execute(check_accounts_sql, (user_id,))
    account_count = cursor.fetchone()[0]

    if account_count > 0:
        print("User cannot be deleted because accounts exist.")
        cursor.close()
        conn.close()
        return False

    check_membership_sql = """
    SELECT COUNT(*)
    FROM Owner_Group_User_Members
    WHERE user_id = %s
    """
    cursor.execute(check_membership_sql, (user_id,))
    membership_count = cursor.fetchone()[0]

    if membership_count > 0:
        print("User cannot be deleted because group membership records exist.")
        cursor.close()
        conn.close()
        return False

    delete_sql = """
    DELETE FROM Users
    WHERE user_id = %s
    """
    cursor.execute(delete_sql, (user_id,))
    conn.commit()

    print("User deleted:", user_id)

    cursor.close()
    conn.close()
    return True


def create_currency(currency_code, currency_name, exchange_rate_to_base):
    conn = get_connection()
    cursor = conn.cursor()

    find_sql = """
    SELECT currency_code
    FROM Currencies
    WHERE currency_code = %s
    """
    cursor.execute(find_sql, (currency_code,))
    row = cursor.fetchone()

    if row is not None:
        print("Currency already exists:", currency_code)
        cursor.close()
        conn.close()
        return currency_code

    insert_sql = """
    INSERT INTO Currencies (
        currency_code,
        currency_name,
        exchange_rate_to_base,
        currency_type
    )
    VALUES (%s, %s, %s, %s)
    """

    cursor.execute(
        insert_sql,
        (
            currency_code,
            currency_name,
            exchange_rate_to_base,
            "NORMAL"
        )
    )
    conn.commit()

    cursor.close()
    conn.close()

    print("Currency created:", currency_code)
    return currency_code


def update_currency(currency_code, currency_name, exchange_rate_to_base):
    conn = get_connection()
    cursor = conn.cursor()

    sql = """
    UPDATE Currencies
    SET
        currency_name = %s,
        exchange_rate_to_base = %s
    WHERE currency_code = %s
      AND currency_type = %s
    """
    cursor.execute(sql, (currency_name, exchange_rate_to_base, currency_code, "NORMAL"))
    conn.commit()

    print("Currency updated:", currency_code)
    print("Rows affected:", cursor.rowcount)

    cursor.close()
    conn.close()


def delete_currency(currency_code):
    conn = get_connection()
    cursor = conn.cursor()

    find_currency_sql = """
    SELECT currency_type
    FROM Currencies
    WHERE currency_code = %s
    """
    cursor.execute(find_currency_sql, (currency_code,))
    currency_row = cursor.fetchone()

    if currency_row is None:
        print("Currency not found:", currency_code)
        cursor.close()
        conn.close()
        return False

    currency_type = currency_row[0]

    if currency_type != "NORMAL":
        print("Only NORMAL currencies can be deleted directly.")
        cursor.close()
        conn.close()
        return False

    check_accounts_sql = """
    SELECT COUNT(*)
    FROM Accounts
    WHERE currency_code = %s
    """
    cursor.execute(check_accounts_sql, (currency_code,))
    account_count = cursor.fetchone()[0]

    if account_count > 0:
        print("Currency cannot be deleted because accounts use it.")
        cursor.close()
        conn.close()
        return False

    check_transactions_sql = """
    SELECT COUNT(*)
    FROM Transactions
    WHERE currency_code = %s
    """
    cursor.execute(check_transactions_sql, (currency_code,))
    tx_count = cursor.fetchone()[0]

    if tx_count > 0:
        print("Currency cannot be deleted because transactions use it.")
        cursor.close()
        conn.close()
        return False

    delete_sql = """
    DELETE FROM Currencies
    WHERE currency_code = %s
    """
    cursor.execute(delete_sql, (currency_code,))
    conn.commit()

    print("Currency deleted:", currency_code)

    cursor.close()
    conn.close()
    return True


def list_currencies():
    conn = get_connection()
    cursor = conn.cursor()

    sql = """
    SELECT currency_code, currency_name, exchange_rate_to_base, currency_type
    FROM Currencies
    ORDER BY currency_code
    """
    cursor.execute(sql)
    rows = cursor.fetchall()

    cursor.close()
    conn.close()

    return rows


def upsert_country(country_code, country_name, outgoing_tax_rate, incoming_tax_rate):
    conn = get_connection()
    cursor = conn.cursor()

    sql = """
    INSERT INTO Countries (
        country_code,
        country_name,
        outgoing_tax_rate,
        incoming_tax_rate
    )
    VALUES (%s, %s, %s, %s)
    ON DUPLICATE KEY UPDATE
        country_code = VALUES(country_code),
        outgoing_tax_rate = VALUES(outgoing_tax_rate),
        incoming_tax_rate = VALUES(incoming_tax_rate)
    """

    cursor.execute(
        sql,
        (
            country_code,
            country_name,
            outgoing_tax_rate,
            incoming_tax_rate
        )
    )
    conn.commit()

    print("Country saved:", country_name)

    cursor.close()
    conn.close()


def delete_country(country_name):
    conn = get_connection()
    cursor = conn.cursor()

    check_country_sql = """
    SELECT country_name
    FROM Countries
    WHERE country_name = %s
    """
    cursor.execute(check_country_sql, (country_name,))
    country_row = cursor.fetchone()

    if country_row is None:
        print("Country not found:", country_name)
        cursor.close()
        conn.close()
        return False

    check_accounts_sql = """
    SELECT COUNT(*)
    FROM Accounts
    WHERE country_name = %s
    """
    cursor.execute(check_accounts_sql, (country_name,))
    account_count = cursor.fetchone()[0]

    if account_count > 0:
        print("Country cannot be deleted because accounts use it.")
        cursor.close()
        conn.close()
        return False

    check_sender_rules_sql = """
    SELECT COUNT(*)
    FROM Geo_Fee_Rules
    WHERE sender_country_name = %s
    """
    cursor.execute(check_sender_rules_sql, (country_name,))
    sender_rule_count = cursor.fetchone()[0]

    if sender_rule_count > 0:
        print("Country cannot be deleted because geo fee rules reference it as sender.")
        cursor.close()
        conn.close()
        return False

    check_receiver_rules_sql = """
    SELECT COUNT(*)
    FROM Geo_Fee_Rules
    WHERE receiver_country_name = %s
    """
    cursor.execute(check_receiver_rules_sql, (country_name,))
    receiver_rule_count = cursor.fetchone()[0]

    if receiver_rule_count > 0:
        print("Country cannot be deleted because geo fee rules reference it as receiver.")
        cursor.close()
        conn.close()
        return False

    delete_sql = """
    DELETE FROM Countries
    WHERE country_name = %s
    """
    cursor.execute(delete_sql, (country_name,))
    conn.commit()

    print("Country deleted:", country_name)

    cursor.close()
    conn.close()
    return True


def list_countries():
    conn = get_connection()
    cursor = conn.cursor()

    sql = """
    SELECT country_name, country_code, outgoing_tax_rate, incoming_tax_rate
    FROM Countries
    ORDER BY country_name
    """
    cursor.execute(sql)
    rows = cursor.fetchall()

    cursor.close()
    conn.close()

    return rows


def set_country_tax_rates(country_name, outgoing_tax_rate, incoming_tax_rate):
    conn = get_connection()
    cursor = conn.cursor()

    sql = """
    UPDATE Countries
    SET
        outgoing_tax_rate = %s,
        incoming_tax_rate = %s
    WHERE country_name = %s
    """

    cursor.execute(sql, (outgoing_tax_rate, incoming_tax_rate, country_name))
    conn.commit()

    print("Country tax rates saved:", country_name)
    print("Rows affected:", cursor.rowcount)

    cursor.close()
    conn.close()


def set_geo_fee_rule(sender_country_name, receiver_country_name, fixed_fee_in_base):
    conn = get_connection()
    cursor = conn.cursor()

    if fixed_fee_in_base == 0:
        delete_sql = """
        DELETE FROM Geo_Fee_Rules
        WHERE sender_country_name = %s
          AND receiver_country_name = %s
        """
        cursor.execute(delete_sql, (sender_country_name, receiver_country_name))
        conn.commit()

        print("Geo fee rule removed:", sender_country_name, "->", receiver_country_name)
        print("Rows affected:", cursor.rowcount)

        cursor.close()
        conn.close()
        return

    upsert_sql = """
    INSERT INTO Geo_Fee_Rules (
        sender_country_name,
        receiver_country_name,
        fixed_fee_in_base
    )
    VALUES (%s, %s, %s)
    ON DUPLICATE KEY UPDATE
        fixed_fee_in_base = VALUES(fixed_fee_in_base)
    """

    cursor.execute(upsert_sql, (sender_country_name, receiver_country_name, fixed_fee_in_base))
    conn.commit()

    print("Geo fee rule saved:", sender_country_name, "->", receiver_country_name)

    cursor.close()
    conn.close()


def delete_geo_fee_rule(sender_country_name, receiver_country_name):
    set_geo_fee_rule(sender_country_name, receiver_country_name, 0)


def list_geo_fee_rules():
    conn = get_connection()
    cursor = conn.cursor()

    sql = """
    SELECT sender_country_name, receiver_country_name, fixed_fee_in_base
    FROM Geo_Fee_Rules
    ORDER BY sender_country_name, receiver_country_name
    """
    cursor.execute(sql)
    rows = cursor.fetchall()

    cursor.close()
    conn.close()

    return rows


def set_volume_tier(tier_id, threshold_in_base, percentage_fee_rate):
    conn = get_connection()
    cursor = conn.cursor()

    upsert_sql = """
    INSERT INTO Volume_Tiers (
        tier_id,
        threshold_in_base,
        percentage_fee_rate
    )
    VALUES (%s, %s, %s)
    ON DUPLICATE KEY UPDATE
        threshold_in_base = VALUES(threshold_in_base),
        percentage_fee_rate = VALUES(percentage_fee_rate)
    """

    cursor.execute(
        upsert_sql,
        (
            tier_id,
            threshold_in_base,
            percentage_fee_rate
        )
    )
    conn.commit()

    print("Volume tier saved:", tier_id)

    cursor.close()
    conn.close()


def delete_volume_tier(tier_id):
    conn = get_connection()
    cursor = conn.cursor()

    sql = """
    DELETE FROM Volume_Tiers
    WHERE tier_id = %s
    """

    cursor.execute(sql, (tier_id,))
    conn.commit()

    print("Volume tier deleted:", tier_id)
    print("Rows affected:", cursor.rowcount)

    cursor.close()
    conn.close()


def list_volume_tiers():
    conn = get_connection()
    cursor = conn.cursor()

    sql = """
    SELECT tier_id, threshold_in_base, percentage_fee_rate
    FROM Volume_Tiers
    ORDER BY tier_id
    """
    cursor.execute(sql)
    rows = cursor.fetchall()

    cursor.close()
    conn.close()

    return rows