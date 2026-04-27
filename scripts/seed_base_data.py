import mysql.connector
from scripts.db_config import DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME
from scripts.simple_tools import hash_password


def upsert_many(cursor, sql, rows):
    for row in rows:
        cursor.execute(sql, row)


def main():
    conn = mysql.connector.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME
    )

    cursor = conn.cursor()

    users = [
        (1, "Alice", "Smith", hash_password("user1"), 0.00),
        (2, "Bob", "Johnson", hash_password("user2"), 0.00),
        (3, "Carol", "Williams", hash_password("user3"), 0.00),
        (4, "David", "Brown", hash_password("user4"), 0.00),
        (5, "Emma", "Jones", hash_password("user5"), 0.00),
        (6, "Frank", "Garcia", hash_password("user6"), 0.00),
        (7, "Grace", "Miller", hash_password("user7"), 0.00),
        (8, "Henry", "Davis", hash_password("user8"), 0.00),
        (9, "Ivy", "Martinez", hash_password("user9"), 0.00),
        (10, "Jack", "Wilson", hash_password("user10"), 0.00),
        (1000, "Bank", "System", hash_password("bank1000"), 18000.00),
        (1001, "Liam", "Taylor", hash_password("liam456"), 11500.00),
        (1002, "Noah", "Clark", hash_password("noah123"), 9500.00)
    ]

    admins = [
        (1, hash_password("admin1")),
        (2, hash_password("admin2")),
        (3, hash_password("admin3")),
        (4, hash_password("admin4")),
        (5, hash_password("admin5")),
        (6, hash_password("admin6")),
        (7, hash_password("admin7")),
        (8, hash_password("admin8")),
        (9, hash_password("admin9")),
        (10, hash_password("admin10"))
    ]

    currencies = [
        ("USD", "US Dollar", 1.000000, "NORMAL"),
        ("EUR", "Euro", 1.100000, "NORMAL"),
        ("JPY", "Japanese Yen", 0.006700, "NORMAL"),
        ("GBP", "British Pound", 1.280000, "NORMAL"),
        ("CNY", "Chinese Yuan", 0.140000, "NORMAL"),
        ("CAD", "Canadian Dollar", 0.730000, "NORMAL"),
        ("AUD", "Australian Dollar", 0.660000, "NORMAL"),
        ("SGD", "Singapore Dollar", 0.740000, "NORMAL"),
        ("BRL", "Brazilian Real", 0.200000, "NORMAL"),
        ("CHF", "Swiss Franc", 1.120000, "NORMAL"),
        ("G1", "Group Alpha Share", 0.000000, "GROUP_SHARE"),
        ("G2", "Group Beta Share", 0.000000, "GROUP_SHARE"),
        ("G3", "Group Gamma Share", 0.000000, "GROUP_SHARE"),
        ("G4", "Group Delta Share", 0.000000, "GROUP_SHARE"),
        ("G5", "Group Epsilon Share", 0.000000, "GROUP_SHARE"),
        ("G6", "Group Zeta Share", 0.000000, "GROUP_SHARE"),
        ("G7", "Group Eta Share", 0.000000, "GROUP_SHARE"),
        ("G8", "Group Theta Share", 0.000000, "GROUP_SHARE"),
        ("G9", "Group Iota Share", 0.000000, "GROUP_SHARE"),
        ("G10", "Group Kappa Share", 0.000000, "GROUP_SHARE")
    ]

    countries = [
        ("US", "United States", 0.020000, 0.010000),
        ("CA", "Canada", 0.018000, 0.009000),
        ("JP", "Japan", 0.015000, 0.008000),
        ("DE", "Germany", 0.019000, 0.011000),
        ("GB", "United Kingdom", 0.017000, 0.010000),
        ("CN", "China", 0.016000, 0.009500),
        ("FR", "France", 0.018500, 0.010500),
        ("SG", "Singapore", 0.014000, 0.007500),
        ("AU", "Australia", 0.017500, 0.009200),
        ("BR", "Brazil", 0.020500, 0.011500)
    ]

    geo_fee_rules = [
        ("United States", "Canada", 2.50),
        ("Canada", "United States", 2.10),
        ("United States", "Japan", 3.80),
        ("Japan", "United States", 3.40),
        ("United States", "Germany", 3.00),
        ("Germany", "United States", 2.70),
        ("United States", "United Kingdom", 2.80),
        ("United Kingdom", "United States", 2.60),
        ("United States", "China", 4.10),
        ("China", "United States", 3.70),
        ("Canada", "Japan", 3.20),
        ("Japan", "Canada", 2.90),
        ("Canada", "Germany", 2.60),
        ("Germany", "Canada", 2.40),
        ("Germany", "France", 2.20),
        ("France", "Germany", 2.00),
        ("Germany", "United Kingdom", 2.40),
        ("United Kingdom", "Germany", 2.70),
        ("China", "Singapore", 3.10),
        ("Singapore", "China", 2.80),
        ("China", "Australia", 3.60),
        ("Australia", "China", 3.20),
        ("Australia", "United Kingdom", 3.50),
        ("United Kingdom", "Australia", 3.00),
        ("Brazil", "United States", 4.20),
        ("United States", "Brazil", 3.90),
        ("Brazil", "Canada", 4.00),
        ("Canada", "Brazil", 3.60),
        ("Singapore", "Japan", 2.90),
        ("Japan", "Singapore", 2.60)
    ]

    volume_tiers = [
        (1, 1000.00, 0.050000),
        (2, 5000.00, 0.040000),
        (3, 10000.00, 0.035000),
        (4, 20000.00, 0.030000),
        (5, 50000.00, 0.025000),
        (6, 100000.00, 0.020000),
        (7, 200000.00, 0.018000),
        (8, 500000.00, 0.015000),
        (9, 1000000.00, 0.012000),
        (10, 999999999.99, 0.010000)
    ]

    owner_groups = [
        (1, "Group Alpha", "G1", 1001, 975650, 0.00),
        (2, "Group Beta", "G2", 1002, 900000, 0.00),
        (3, "Group Gamma", "G3", 1, 1000000, 0.00),
        (4, "Group Delta", "G4", 2, 1000000, 0.00),
        (5, "Group Epsilon", "G5", 3, 1000000, 0.00),
        (6, "Group Zeta", "G6", 4, 1000000, 0.00),
        (7, "Group Eta", "G7", 5, 1000000, 0.00),
        (8, "Group Theta", "G8", 6, 1000000, 0.00),
        (9, "Group Iota", "G9", 7, 1000000, 0.00),
        (10, "Group Kappa", "G10", 8, 1000000, 0.00)
    ]

    owner_group_user_members = [
        (1, 1001, 845650),
        (1, 1002, 80000),
        (2, 1002, 800000),
        (3, 1, 990000),
        (4, 2, 990000),
        (5, 3, 990000),
        (6, 4, 990000),
        (7, 5, 990000),
        (8, 6, 990000),
        (9, 7, 990000),
        (10, 8, 990000)
    ]

    owner_group_group_members = [
        (1, 2, 50000),
        (2, 1, 100000),
        (3, 1, 10000),
        (4, 1, 10000),
        (5, 1, 10000),
        (6, 1, 10000),
        (7, 1, 10000),
        (8, 1, 10000),
        (9, 1, 10000),
        (10, 1, 10000)
    ]

    accounts = [
        (1, 1000, None, "USD", "United States", 99981175.25),
        (2, 1001, None, "USD", "United States", 9026.45),
        (3, 1002, None, "USD", "Canada", 8879.00),
        (4, 1001, None, "G1", "United States", 845650.00),
        (5, 1002, None, "G2", "United States", 800000.00),
        (6, None, 1, "USD", "United States", 5000.00),
        (7, None, 2, "USD", "Canada", 3000.00),
        (8, None, 2, "G1", "Canada", 50000.00),
        (9, None, 1, "G2", "United States", 100000.00),
        (10, 1002, None, "G1", "Canada", 80000.00),
        (11, 1, None, "G3", "United States", 990000.00),
        (12, 2, None, "G4", "United States", 990000.00),
        (13, 3, None, "G5", "United States", 990000.00),
        (14, 4, None, "G6", "United States", 990000.00),
        (15, 5, None, "G7", "United States", 990000.00),
        (16, 6, None, "G8", "United States", 990000.00),
        (17, 7, None, "G9", "United States", 990000.00),
        (18, 8, None, "G10", "United States", 990000.00),
        (19, None, 1, "G3", "United States", 10000.00),
        (20, None, 1, "G4", "United States", 10000.00),
        (21, None, 1, "G5", "United States", 10000.00),
        (22, None, 1, "G6", "United States", 10000.00),
        (23, None, 1, "G7", "United States", 10000.00),
        (24, None, 1, "G8", "United States", 10000.00),
        (25, None, 1, "G9", "United States", 10000.00),
        (26, None, 1, "G10", "United States", 10000.00)
    ]

    transactions = [
        (1, "TRANSFER", 1, 2, "United States", "United States", "USD", 10000.00, 1.000000, "2026-04-26 19:35:41", 0.00, 0.035000, 0.000000, 0.000000, 0.00, 350.00),
        (2, "TRANSFER", 1, 3, "United States", "Canada", "USD", 8000.00, 1.000000, "2026-04-26 19:35:41", 2.75, 0.030000, 0.020000, 0.009000, 232.00, 242.75),
        (3, "TRANSFER", 2, 3, "United States", "Canada", "USD", 1200.00, 1.000000, "2026-04-26 19:35:41", 2.75, 0.030000, 0.020000, 0.009000, 34.80, 38.75),
        (4, "TRANSFER", 3, 2, "Canada", "United States", "USD", 300.00, 1.000000, "2026-04-26 19:35:41", 2.10, 0.035000, 0.018000, 0.010000, 8.40, 12.60),
        (5, "ISSUANCE", None, 4, None, "United States", "G1", 1000000.00, 0.000000, "2026-04-26 19:35:41", 0.00, 0.000000, 0.000000, 0.000000, 0.00, 0.00),
        (6, "ISSUANCE", None, 5, None, "United States", "G2", 800000.00, 0.000000, "2026-04-26 19:35:41", 0.00, 0.000000, 0.000000, 0.000000, 0.00, 0.00),
        (7, "ISSUANCE", None, 9, None, "United States", "G2", 100000.00, 0.000000, "2026-04-26 19:35:41", 0.00, 0.000000, 0.000000, 0.000000, 0.00, 0.00),
        (8, "TRANSFER", 4, 10, "United States", "Canada", "G1", 100000.00, 0.000000, "2026-04-26 19:35:41", 0.00, 0.000000, 0.020000, 0.009000, 2900.00, 0.00),
        (9, "TRANSFER", 4, 8, "United States", "Canada", "G1", 50000.00, 0.000000, "2026-04-26 19:35:41", 0.00, 0.000000, 0.020000, 0.009000, 1450.00, 0.00),
        (10, "BURN", 10, None, "Canada", None, "G1", 20000.00, 0.000000, "2026-04-26 19:35:41", 0.00, 0.000000, 0.000000, 0.000000, 0.00, 0.00),
        (11, "ISSUANCE", None, 11, None, "United States", "G3", 1000000.00, 0.000000, "2026-04-26 19:35:42", 0.00, 0.000000, 0.000000, 0.000000, 0.00, 0.00),
        (12, "ISSUANCE", None, 12, None, "United States", "G4", 1000000.00, 0.000000, "2026-04-26 19:35:42", 0.00, 0.000000, 0.000000, 0.000000, 0.00, 0.00),
        (13, "ISSUANCE", None, 13, None, "United States", "G5", 1000000.00, 0.000000, "2026-04-26 19:35:42", 0.00, 0.000000, 0.000000, 0.000000, 0.00, 0.00),
        (14, "ISSUANCE", None, 14, None, "United States", "G6", 1000000.00, 0.000000, "2026-04-26 19:35:42", 0.00, 0.000000, 0.000000, 0.000000, 0.00, 0.00),
        (15, "ISSUANCE", None, 15, None, "United States", "G7", 1000000.00, 0.000000, "2026-04-26 19:35:42", 0.00, 0.000000, 0.000000, 0.000000, 0.00, 0.00),
        (16, "ISSUANCE", None, 16, None, "United States", "G8", 1000000.00, 0.000000, "2026-04-26 19:35:42", 0.00, 0.000000, 0.000000, 0.000000, 0.00, 0.00),
        (17, "ISSUANCE", None, 17, None, "United States", "G9", 1000000.00, 0.000000, "2026-04-26 19:35:42", 0.00, 0.000000, 0.000000, 0.000000, 0.00, 0.00),
        (18, "ISSUANCE", None, 18, None, "United States", "G10", 1000000.00, 0.000000, "2026-04-26 19:35:42", 0.00, 0.000000, 0.000000, 0.000000, 0.00, 0.00),
        (19, "TRANSFER", 11, 19, "United States", "United States", "G3", 10000.00, 0.000000, "2026-04-26 19:35:42", 0.00, 0.000000, 0.000000, 0.000000, 0.00, 0.00),
        (20, "TRANSFER", 12, 20, "United States", "United States", "G4", 10000.00, 0.000000, "2026-04-26 19:35:42", 0.00, 0.000000, 0.000000, 0.000000, 0.00, 0.00),
        (21, "TRANSFER", 13, 21, "United States", "United States", "G5", 10000.00, 0.000000, "2026-04-26 19:35:42", 0.00, 0.000000, 0.000000, 0.000000, 0.00, 0.00),
        (22, "TRANSFER", 14, 22, "United States", "United States", "G6", 10000.00, 0.000000, "2026-04-26 19:35:42", 0.00, 0.000000, 0.000000, 0.000000, 0.00, 0.00),
        (23, "TRANSFER", 15, 23, "United States", "United States", "G7", 10000.00, 0.000000, "2026-04-26 19:35:42", 0.00, 0.000000, 0.000000, 0.000000, 0.00, 0.00),
        (24, "TRANSFER", 16, 24, "United States", "United States", "G8", 10000.00, 0.000000, "2026-04-26 19:35:42", 0.00, 0.000000, 0.000000, 0.000000, 0.00, 0.00),
        (25, "TRANSFER", 17, 25, "United States", "United States", "G9", 10000.00, 0.000000, "2026-04-26 19:35:42", 0.00, 0.000000, 0.000000, 0.000000, 0.00, 0.00),
        (26, "TRANSFER", 18, 26, "United States", "United States", "G10", 10000.00, 0.000000, "2026-04-26 19:35:42", 0.00, 0.000000, 0.000000, 0.000000, 0.00, 0.00)
    ]

    upsert_many(
        cursor,
        """
        INSERT INTO Users (user_id, first_name, last_name, password_hash, total_transaction_volume_in_base)
        VALUES (%s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
            first_name = VALUES(first_name),
            last_name = VALUES(last_name),
            password_hash = VALUES(password_hash),
            total_transaction_volume_in_base = VALUES(total_transaction_volume_in_base)
        """,
        users
    )

    upsert_many(
        cursor,
        """
        INSERT INTO Admins (admin_id, password_hash)
        VALUES (%s, %s)
        ON DUPLICATE KEY UPDATE
            password_hash = VALUES(password_hash)
        """,
        admins
    )

    upsert_many(
        cursor,
        """
        INSERT INTO Currencies (currency_code, currency_name, exchange_rate_to_base, currency_type)
        VALUES (%s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
            currency_name = VALUES(currency_name),
            exchange_rate_to_base = VALUES(exchange_rate_to_base),
            currency_type = VALUES(currency_type)
        """,
        currencies
    )

    upsert_many(
        cursor,
        """
        INSERT INTO Countries (country_code, country_name, outgoing_tax_rate, incoming_tax_rate)
        VALUES (%s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
            country_code = VALUES(country_code),
            outgoing_tax_rate = VALUES(outgoing_tax_rate),
            incoming_tax_rate = VALUES(incoming_tax_rate)
        """,
        countries
    )

    upsert_many(
        cursor,
        """
        INSERT INTO Geo_Fee_Rules (sender_country_name, receiver_country_name, fixed_fee_in_base)
        VALUES (%s, %s, %s)
        ON DUPLICATE KEY UPDATE
            fixed_fee_in_base = VALUES(fixed_fee_in_base)
        """,
        geo_fee_rules
    )

    upsert_many(
        cursor,
        """
        INSERT INTO Volume_Tiers (tier_id, threshold_in_base, percentage_fee_rate)
        VALUES (%s, %s, %s)
        ON DUPLICATE KEY UPDATE
            threshold_in_base = VALUES(threshold_in_base),
            percentage_fee_rate = VALUES(percentage_fee_rate)
        """,
        volume_tiers
    )

    upsert_many(
        cursor,
        """
        INSERT INTO Owner_Groups (owner_group_id, group_name, stock_currency_code, representative_user_id, total_share, total_transaction_volume_in_base)
        VALUES (%s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
            group_name = VALUES(group_name),
            stock_currency_code = VALUES(stock_currency_code),
            representative_user_id = VALUES(representative_user_id),
            total_share = VALUES(total_share),
            total_transaction_volume_in_base = VALUES(total_transaction_volume_in_base)
        """,
        owner_groups
    )

    upsert_many(
        cursor,
        """
        INSERT INTO Owner_Group_User_Members (owner_group_id, user_id, share_count)
        VALUES (%s, %s, %s)
        ON DUPLICATE KEY UPDATE
            share_count = VALUES(share_count)
        """,
        owner_group_user_members
    )

    upsert_many(
        cursor,
        """
        INSERT INTO Owner_Group_Group_Members (parent_group_id, member_group_id, share_count)
        VALUES (%s, %s, %s)
        ON DUPLICATE KEY UPDATE
            share_count = VALUES(share_count)
        """,
        owner_group_group_members
    )

    upsert_many(
        cursor,
        """
        INSERT INTO Accounts (account_id, user_id, owner_group_id, currency_code, country_name, balance)
        VALUES (%s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
            user_id = VALUES(user_id),
            owner_group_id = VALUES(owner_group_id),
            currency_code = VALUES(currency_code),
            country_name = VALUES(country_name),
            balance = VALUES(balance)
        """,
        accounts
    )

    upsert_many(
        cursor,
        """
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
        ON DUPLICATE KEY UPDATE
            tx_type = VALUES(tx_type),
            sender_account_id = VALUES(sender_account_id),
            receiver_account_id = VALUES(receiver_account_id),
            sender_country_name = VALUES(sender_country_name),
            receiver_country_name = VALUES(receiver_country_name),
            currency_code = VALUES(currency_code),
            amount = VALUES(amount),
            exchange_rate_to_base_at_tx = VALUES(exchange_rate_to_base_at_tx),
            timestamp = VALUES(timestamp),
            geo_fixed_fee_in_base = VALUES(geo_fixed_fee_in_base),
            volume_fee_rate = VALUES(volume_fee_rate),
            outgoing_tax_rate = VALUES(outgoing_tax_rate),
            incoming_tax_rate = VALUES(incoming_tax_rate),
            total_tax_deduction = VALUES(total_tax_deduction),
            total_fee_deduction = VALUES(total_fee_deduction)
        """,
        transactions
    )

    conn.commit()

    print("Base data inserted successfully.")

    cursor.close()
    conn.close()


if __name__ == "__main__":
    main()
