from scripts.db_utils import get_connection


def format_money(value):
    if value is None:
        return "N/A"
    return "{:.2f}".format(float(value))


def solve_linear_system(matrix, vector):
    n = len(vector)

    a = []
    i = 0
    while i < n:
        row = []
        j = 0
        while j < n:
            row.append(float(matrix[i][j]))
            j = j + 1
        row.append(float(vector[i]))
        a.append(row)
        i = i + 1

    col = 0
    while col < n:
        pivot = col
        row = col
        while row < n:
            if abs(a[row][col]) > abs(a[pivot][col]):
                pivot = row
            row = row + 1

        if abs(a[pivot][col]) < 1e-12:
            return None

        if pivot != col:
            temp = a[col]
            a[col] = a[pivot]
            a[pivot] = temp

        pivot_value = a[col][col]
        j = col
        while j <= n:
            a[col][j] = a[col][j] / pivot_value
            j = j + 1

        row = 0
        while row < n:
            if row != col:
                factor = a[row][col]
                j = col
                while j <= n:
                    a[row][j] = a[row][j] - factor * a[col][j]
                    j = j + 1
            row = row + 1

        col = col + 1

    result = []
    i = 0
    while i < n:
        result.append(a[i][n])
        i = i + 1

    return result


def load_group_context(cursor):
    cursor.execute(
        """
        SELECT owner_group_id, group_name, stock_currency_code, total_share
        FROM Owner_Groups
        ORDER BY owner_group_id
        """
    )
    group_rows = cursor.fetchall()

    groups = {}
    group_ids = []
    i = 0
    while i < len(group_rows):
        row = group_rows[i]
        group_id = row[0]
        groups[group_id] = {
            "group_name": row[1],
            "stock_currency_code": row[2],
            "total_share": float(row[3])
        }
        group_ids.append(group_id)
        i = i + 1

    cursor.execute(
        """
        SELECT
            a.owner_group_id,
            a.account_id,
            a.currency_code,
            a.balance,
            c.currency_type,
            c.exchange_rate_to_base
        FROM Accounts a
        JOIN Currencies c
            ON a.currency_code = c.currency_code
        WHERE a.owner_group_id IS NOT NULL
        ORDER BY a.owner_group_id, a.account_id
        """
    )
    account_rows = cursor.fetchall()

    group_accounts = {}
    direct_values = {}

    i = 0
    while i < len(group_ids):
        group_accounts[group_ids[i]] = []
        direct_values[group_ids[i]] = 0.0
        i = i + 1

    i = 0
    while i < len(account_rows):
        row = account_rows[i]
        owner_group_id = row[0]
        account_id = row[1]
        currency_code = row[2]
        balance = float(row[3])
        currency_type = row[4]
        exchange_rate_to_base = float(row[5])

        group_accounts[owner_group_id].append({
            "account_id": account_id,
            "currency_code": currency_code,
            "balance": balance,
            "currency_type": currency_type,
            "exchange_rate_to_base": exchange_rate_to_base
        })

        if currency_type == "NORMAL":
            direct_values[owner_group_id] = direct_values[owner_group_id] + balance * exchange_rate_to_base

        i = i + 1

    cursor.execute(
        """
        SELECT parent_group_id, member_group_id, share_count
        FROM Owner_Group_Group_Members
        ORDER BY parent_group_id, member_group_id
        """
    )
    holding_rows = cursor.fetchall()

    holdings_by_holder = {}
    i = 0
    while i < len(group_ids):
        holdings_by_holder[group_ids[i]] = []
        i = i + 1

    i = 0
    while i < len(holding_rows):
        row = holding_rows[i]
        issuer_group_id = row[0]
        holder_group_id = row[1]
        share_count = float(row[2])

        if holder_group_id in holdings_by_holder:
            holdings_by_holder[holder_group_id].append({
                "issuer_group_id": issuer_group_id,
                "share_count": share_count
            })

        i = i + 1

    return groups, group_ids, group_accounts, direct_values, holdings_by_holder


def detect_cycle_from_group(group_id, holdings_by_holder):
    visited = set()
    path = set()

    def dfs(current_group_id):
        if current_group_id in path:
            return True

        if current_group_id in visited:
            return False

        visited.add(current_group_id)
        path.add(current_group_id)

        children = holdings_by_holder[current_group_id]
        i = 0
        while i < len(children):
            issuer_group_id = children[i]["issuer_group_id"]
            if dfs(issuer_group_id):
                return True
            i = i + 1

        path.remove(current_group_id)
        return False

    return dfs(group_id)


def compute_group_values(cursor):
    groups, group_ids, group_accounts, direct_values, holdings_by_holder = load_group_context(cursor)

    n = len(group_ids)
    if n == 0:
        return groups, group_accounts, holdings_by_holder, {}, {}

    index_by_group_id = {}
    i = 0
    while i < n:
        index_by_group_id[group_ids[i]] = i
        i = i + 1

    matrix = []
    i = 0
    while i < n:
        row = []
        j = 0
        while j < n:
            if i == j:
                row.append(1.0)
            else:
                row.append(0.0)
            j = j + 1
        matrix.append(row)
        i = i + 1

    vector = []
    i = 0
    while i < n:
        vector.append(float(direct_values[group_ids[i]]))
        i = i + 1

    holder_index = 0
    while holder_index < n:
        holder_group_id = group_ids[holder_index]
        holdings = holdings_by_holder[holder_group_id]

        j = 0
        while j < len(holdings):
            issuer_group_id = holdings[j]["issuer_group_id"]
            share_count = float(holdings[j]["share_count"])
            total_share = float(groups[issuer_group_id]["total_share"])

            if total_share > 0:
                issuer_index = index_by_group_id[issuer_group_id]
                matrix[holder_index][issuer_index] = matrix[holder_index][issuer_index] - (share_count / total_share)

            j = j + 1

        holder_index = holder_index + 1

    solved = solve_linear_system(matrix, vector)

    group_values = {}
    per_share_values = {}

    if solved is None:
        i = 0
        while i < n:
            group_id = group_ids[i]
            group_values[group_id] = None
            per_share_values[group_id] = None
            i = i + 1
    else:
        i = 0
        while i < n:
            group_id = group_ids[i]
            group_value = solved[i]
            if abs(group_value) < 1e-9:
                group_value = 0.0
            group_values[group_id] = group_value

            total_share = float(groups[group_id]["total_share"])
            if total_share > 0:
                per_share_values[group_id] = group_value / total_share
            else:
                per_share_values[group_id] = 0.0

            i = i + 1

    return groups, group_accounts, holdings_by_holder, group_values, per_share_values


def build_group_asset_tree_lines(group_id, groups, group_accounts, holdings_by_holder, group_values, per_share_values, level, visited_path):
    lines = []
    indent = "    " * level

    group_name = groups[group_id]["group_name"]
    lines.append(indent + "Group: " + group_name + " (id=" + str(group_id) + ", total_value=" + format_money(group_values[group_id]) + ")")

    accounts = group_accounts[group_id]
    if len(accounts) == 0:
        lines.append(indent + "    " + "No owned accounts.")

    i = 0
    while i < len(accounts):
        account = accounts[i]

        if account["currency_type"] == "NORMAL":
            value = account["balance"] * account["exchange_rate_to_base"]
            lines.append(
                indent
                + "    "
                + account["currency_code"]
                + " | units="
                + format_money(account["balance"])
                + " | value="
                + format_money(value)
            )
        else:
            cursor_like_currency = account["currency_code"]
            share_value = None

            cursor_group_id = None
            keys = list(groups.keys())
            j = 0
            while j < len(keys):
                gid = keys[j]
                if groups[gid]["stock_currency_code"] == cursor_like_currency:
                    cursor_group_id = gid
                    break
                j = j + 1

            if cursor_group_id is not None and per_share_values[cursor_group_id] is not None:
                share_value = account["balance"] * per_share_values[cursor_group_id]

            lines.append(
                indent
                + "    "
                + account["currency_code"]
                + " (share)"
                + " | units="
                + format_money(account["balance"])
                + " | value="
                + format_money(share_value)
            )

            if cursor_group_id is not None:
                if cursor_group_id in visited_path:
                    lines.append(indent + "        " + "Tree expansion not supported because cross ownership was detected.")
                else:
                    new_path = set(visited_path)
                    new_path.add(cursor_group_id)
                    child_lines = build_group_asset_tree_lines(
                        cursor_group_id,
                        groups,
                        group_accounts,
                        holdings_by_holder,
                        group_values,
                        per_share_values,
                        level + 2,
                        new_path
                    )
                    k = 0
                    while k < len(child_lines):
                        lines.append(child_lines[k])
                        k = k + 1

        i = i + 1

    return lines


def fetch_account_transactions(cursor, account_id):
    cursor.execute(
        """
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
        """,
        (account_id, account_id)
    )
    return cursor.fetchall()


def get_account_info_data(cursor, account_id):
    cursor.execute(
        """
        SELECT
            a.account_id,
            a.user_id,
            a.owner_group_id,
            a.currency_code,
            a.country_name,
            a.balance,
            c.currency_name,
            c.currency_type,
            c.exchange_rate_to_base
        FROM Accounts a
        JOIN Currencies c
            ON a.currency_code = c.currency_code
        WHERE a.account_id = %s
        """,
        (account_id,)
    )
    row = cursor.fetchone()

    if row is None:
        return None

    groups, group_accounts, holdings_by_holder, group_values, per_share_values = compute_group_values(cursor)

    user_id = row[1]
    owner_group_id = row[2]
    currency_code = row[3]
    country_name = row[4]
    balance = float(row[5])
    currency_name = row[6]
    currency_type = row[7]
    exchange_rate_to_base = float(row[8])

    owner_label = ""
    if user_id is not None:
        owner_label = "USER " + str(user_id)
    else:
        owner_label = "GROUP " + str(owner_group_id)

    estimated_value = None
    tree_lines = []
    cycle_detected = False

    if currency_type == "NORMAL":
        estimated_value = balance * exchange_rate_to_base
    else:
        issuer_group_id = None
        keys = list(groups.keys())
        i = 0
        while i < len(keys):
            gid = keys[i]
            if groups[gid]["stock_currency_code"] == currency_code:
                issuer_group_id = gid
                break
            i = i + 1

        if issuer_group_id is not None:
            if per_share_values[issuer_group_id] is not None:
                estimated_value = balance * per_share_values[issuer_group_id]

            cycle_detected = detect_cycle_from_group(issuer_group_id, holdings_by_holder)

            if not cycle_detected:
                tree_lines = build_group_asset_tree_lines(
                    issuer_group_id,
                    groups,
                    group_accounts,
                    holdings_by_holder,
                    group_values,
                    per_share_values,
                    1,
                    set([issuer_group_id])
                )

    tx_rows = fetch_account_transactions(cursor, account_id)

    return {
        "account_id": account_id,
        "owner_label": owner_label,
        "country_name": country_name,
        "currency_code": currency_code,
        "currency_name": currency_name,
        "currency_type": currency_type,
        "balance": balance,
        "estimated_value": estimated_value,
        "cycle_detected": cycle_detected,
        "tree_lines": tree_lines,
        "transactions": tx_rows
    }


def view_account_info(account_id):
    conn = get_connection()
    cursor = conn.cursor()

    data = get_account_info_data(cursor, account_id)

    if data is None:
        print("Account not found:", account_id)
        cursor.close()
        conn.close()
        return

    print("===== ACCOUNT INFO =====")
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

    print("Related Transactions:")
    tx_rows = data["transactions"]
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

    print("===== END ACCOUNT INFO =====")

    cursor.close()
    conn.close()
