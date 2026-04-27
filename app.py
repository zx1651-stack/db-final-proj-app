import mysql.connector
import os

from flask import Flask, render_template, request, redirect, session

from scripts.db_utils import get_connection
from scripts.simple_tools import register_user
from scripts.simple_tools import verify_user_login
from scripts.simple_tools import change_user_password
from scripts.simple_tools import verify_admin_login
from scripts.simple_tools import create_currency
from scripts.simple_tools import update_currency
from scripts.simple_tools import delete_currency
from scripts.simple_tools import list_currencies
from scripts.simple_tools import upsert_country
from scripts.simple_tools import delete_country
from scripts.simple_tools import list_countries
from scripts.simple_tools import set_geo_fee_rule
from scripts.simple_tools import delete_geo_fee_rule
from scripts.simple_tools import list_geo_fee_rules
from scripts.simple_tools import set_volume_tier
from scripts.simple_tools import delete_volume_tier
from scripts.simple_tools import list_volume_tiers
from scripts.group_tools import create_group_for_user
from scripts.group_tools import list_represented_groups
from scripts.group_tools import list_member_groups
from scripts.group_tools import list_group_accounts
from scripts.group_tools import list_group_user_members
from scripts.group_tools import list_group_group_members
from scripts.group_tools import get_group_stock_currency_code
from scripts.transaction_tools import create_account
from scripts.transaction_tools import list_user_accounts
from scripts.transaction_tools import submit_transfer
from scripts.transaction_tools import create_burn_transaction
from scripts.transaction_tools import list_account_transactions
from scripts.transaction_tools import list_all_transactions
from scripts.transaction_tools import get_account_currency
from scripts.transaction_tools import list_receiver_accounts_by_currency
from scripts.account_info_tools import get_account_info_data
from scripts.account_info_tools import compute_group_values


app = Flask(__name__)
if "SECRET_KEY" in os.environ:
    app.secret_key = os.environ["SECRET_KEY"]
else:
    app.secret_key = "milestone4_secret_key"


def format_money(value):
    if value is None:
        return "N/A"
    return "{:.2f}".format(float(value))


def user_logged_in():
    return "user_id" in session


def admin_logged_in():
    return "admin_id" in session


def current_user_id():
    return session["user_id"]


def current_admin_id():
    return session["admin_id"]


def fetch_user_basic(user_id):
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
    cursor.close()
    conn.close()
    return row


def fetch_group_basic(owner_group_id):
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
    cursor.close()
    conn.close()
    return row


def fetch_all_accounts():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT account_id, user_id, owner_group_id, currency_code, country_name, balance
        FROM Accounts
        ORDER BY account_id
        """
    )
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows


def fetch_account_owner(account_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT user_id, owner_group_id
        FROM Accounts
        WHERE account_id = %s
        """,
        (account_id,)
    )
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    return row


def is_group_representative(user_id, owner_group_id):
    row = fetch_group_basic(owner_group_id)
    if row is None:
        return False
    return row[3] == user_id


def is_group_user_member(user_id, owner_group_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT share_count
        FROM Owner_Group_User_Members
        WHERE owner_group_id = %s
          AND user_id = %s
        """,
        (owner_group_id, user_id)
    )
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    if row is None:
        return False
    return True


def can_view_account(user_id, account_id):
    owner = fetch_account_owner(account_id)
    if owner is None:
        return False
    if owner[0] == user_id:
        return True
    if owner[1] is not None:
        if is_group_representative(user_id, owner[1]):
            return True
    return False


def can_transfer_from_account(user_id, account_id):
    return can_view_account(user_id, account_id)


def fetch_account_detail(account_id):
    conn = get_connection()
    cursor = conn.cursor()
    data = get_account_info_data(cursor, account_id)
    cursor.close()
    conn.close()
    return data


def fetch_user_transactions(user_id):
    conn = get_connection()
    cursor = conn.cursor()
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
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows


def fetch_group_transactions(owner_group_id):
    conn = get_connection()
    cursor = conn.cursor()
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
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows


def fetch_user_current_status(user_id):
    account_rows = list_user_accounts(user_id)
    accounts = []
    total_value = 0.0
    i = 0
    while i < len(account_rows):
        account_id = account_rows[i][0]
        data = fetch_account_detail(account_id)
        accounts.append(data)
        if data["estimated_value"] is not None:
            total_value = total_value + data["estimated_value"]
        i = i + 1
    return accounts, total_value


def fetch_group_current_status(owner_group_id):
    group_row = fetch_group_basic(owner_group_id)
    account_rows = list_group_accounts(owner_group_id)
    accounts = []
    i = 0
    while i < len(account_rows):
        account_id = account_rows[i][0]
        data = fetch_account_detail(account_id)
        accounts.append(data)
        i = i + 1
    conn = get_connection()
    cursor = conn.cursor()
    groups, group_accounts, holdings_by_holder, group_values, per_share_values = compute_group_values(cursor)
    cursor.close()
    conn.close()
    group_value = None
    if group_row is not None:
        group_value = group_values[group_row[0]]
    return group_row, accounts, group_value


@app.route("/")
def entry_page():
    return render_template("entry.html")


@app.route("/user/login", methods=["GET", "POST"])
def user_login():
    message = ""
    if request.method == "POST":
        user_id = int(request.form["user_id"])
        password = request.form["password"]
        status = verify_user_login(user_id, password)
        if status == "LOGIN_SUCCESS":
            session.clear()
            session["user_id"] = user_id
            return redirect("/user/dashboard")
        message = status
    return render_template("user_login.html", message=message)


@app.route("/user/register", methods=["GET", "POST"])
def user_register():
    message = ""
    if request.method == "POST":
        first_name = request.form["first_name"]
        last_name = request.form["last_name"]
        password = request.form["password"]
        confirm_password = request.form["confirm_password"]
        if password != confirm_password:
            message = "PASSWORDS_DO_NOT_MATCH"
        else:
            user_id = register_user(first_name, last_name, password)
            session.clear()
            session["user_id"] = user_id
            return redirect("/user/dashboard")
    return render_template("user_register.html", message=message)


@app.route("/user/dashboard")
def user_dashboard():
    if not user_logged_in():
        return redirect("/user/login")
    user = fetch_user_basic(current_user_id())
    return render_template("user_dashboard.html", user=user, money=format_money)


@app.route("/user/password", methods=["GET", "POST"])
def user_password():
    if not user_logged_in():
        return redirect("/user/login")
    message = ""
    if request.method == "POST":
        old_password = request.form["old_password"]
        new_password = request.form["new_password"]
        confirm_password = request.form["confirm_password"]
        if new_password != confirm_password:
            message = "PASSWORDS_DO_NOT_MATCH"
        else:
            message = change_user_password(current_user_id(), old_password, new_password)
    return render_template("user_password.html", message=message)


@app.route("/user/accounts")
def user_accounts():
    if not user_logged_in():
        return redirect("/user/login")
    rows = list_user_accounts(current_user_id())
    return render_template("user_accounts.html", rows=rows, money=format_money)


@app.route("/user/accounts/new", methods=["GET", "POST"])
def user_account_new():
    if not user_logged_in():
        return redirect("/user/login")
    message = ""
    if request.method == "POST":
        currency_code = request.form["currency_code"]
        country_name = request.form["country_name"]
        create_account(currency_code, country_name, user_id=current_user_id())
        return redirect("/user/accounts")
    return render_template("account_new.html", message=message, currencies=list_currencies(), countries=list_countries(), group_id=None)


@app.route("/account/<int:account_id>")
def account_detail(account_id):
    if not user_logged_in():
        return redirect("/user/login")
    if not can_view_account(current_user_id(), account_id):
        return redirect("/user/dashboard")
    data = fetch_account_detail(account_id)
    can_transfer = can_transfer_from_account(current_user_id(), account_id)
    return render_template("account_detail.html", data=data, can_transfer=can_transfer, money=format_money)


@app.route("/account/<int:account_id>/burn", methods=["GET", "POST"])
def account_burn(account_id):
    if not user_logged_in():
        return redirect("/user/login")
    if not can_transfer_from_account(current_user_id(), account_id):
        return redirect("/user/dashboard")
    message = ""
    data = fetch_account_detail(account_id)
    if data["currency_type"] != "GROUP_SHARE":
        return redirect("/account/" + str(account_id))
    if request.method == "POST":
        amount = float(request.form["amount"])
        if amount < 100:
            message = "Burn failed: share burn amount must be at least 100."
        else:
            try:
                create_burn_transaction(account_id, data["currency_code"], amount)
                return redirect("/account/" + str(account_id))
            except mysql.connector.Error as error:
                message = "Burn failed: " + error.msg
    return render_template("account_burn.html", data=data, message=message, money=format_money)


@app.route("/account/<int:account_id>/transfer", methods=["GET", "POST"])
def account_transfer(account_id):
    if not user_logged_in():
        return redirect("/user/login")
    if not can_transfer_from_account(current_user_id(), account_id):
        return redirect("/user/dashboard")
    message = ""
    data = fetch_account_detail(account_id)
    accounts = list_receiver_accounts_by_currency(data["currency_code"])
    if request.method == "POST":
        receiver_account_id = int(request.form["receiver_account_id"])
        amount = float(request.form["amount"])
        receiver_currency_code = get_account_currency(receiver_account_id)
        if data["currency_type"] == "GROUP_SHARE" and amount < 100:
            message = "Transfer failed: share transfer amount must be at least 100."
        elif receiver_currency_code is None:
            message = "Transfer failed: receiver account does not exist."
        elif receiver_currency_code != data["currency_code"]:
            message = "Transfer failed: receiver account currency must match sender account currency."
        else:
            try:
                submit_transfer(account_id, receiver_account_id, amount)
                return redirect("/account/" + str(account_id))
            except mysql.connector.Error as error:
                message = "Transfer failed: " + error.msg
    return render_template("account_transfer.html", data=data, accounts=accounts, message=message, money=format_money)


@app.route("/account/<int:account_id>/transactions")
def account_transactions(account_id):
    if not user_logged_in():
        return redirect("/user/login")
    if not can_view_account(current_user_id(), account_id):
        return redirect("/user/dashboard")
    rows = list_account_transactions(account_id)
    return render_template("transactions.html", title="Account Transaction History", rows=rows, back_url="/account/" + str(account_id), money=format_money)


@app.route("/user/groups")
def user_groups():
    if not user_logged_in():
        return redirect("/user/login")
    represented = list_represented_groups(current_user_id())
    member = list_member_groups(current_user_id())
    return render_template("user_groups.html", represented=represented, member=member, money=format_money)


@app.route("/user/groups/new", methods=["GET", "POST"])
def user_group_new():
    if not user_logged_in():
        return redirect("/user/login")
    message = ""
    if request.method == "POST":
        group_name = request.form["group_name"]
        total_share = float(request.form["total_share"])
        create_group_for_user(current_user_id(), group_name, total_share)
        return redirect("/user/groups")
    return render_template("group_new.html", message=message)


@app.route("/group/<int:owner_group_id>")
def group_detail(owner_group_id):
    if not user_logged_in():
        return redirect("/user/login")
    if not is_group_representative(current_user_id(), owner_group_id) and not is_group_user_member(current_user_id(), owner_group_id):
        return redirect("/user/groups")
    group = fetch_group_basic(owner_group_id)
    accounts = list_group_accounts(owner_group_id)
    representative = is_group_representative(current_user_id(), owner_group_id)
    return render_template("group_detail.html", group=group, accounts=accounts, representative=representative, money=format_money)


@app.route("/group/<int:owner_group_id>/accounts/new", methods=["GET", "POST"])
def group_account_new(owner_group_id):
    if not user_logged_in():
        return redirect("/user/login")
    if not is_group_representative(current_user_id(), owner_group_id):
        return redirect("/group/" + str(owner_group_id))
    message = ""
    if request.method == "POST":
        currency_code = request.form["currency_code"]
        country_name = request.form["country_name"]
        create_account(currency_code, country_name, owner_group_id=owner_group_id)
        return redirect("/group/" + str(owner_group_id))
    return render_template("account_new.html", message=message, currencies=list_currencies(), countries=list_countries(), group_id=owner_group_id)


@app.route("/group/<int:owner_group_id>/members")
def group_members(owner_group_id):
    if not user_logged_in():
        return redirect("/user/login")
    if not is_group_representative(current_user_id(), owner_group_id) and not is_group_user_member(current_user_id(), owner_group_id):
        return redirect("/user/groups")
    user_members = list_group_user_members(owner_group_id)
    group_members = list_group_group_members(owner_group_id)
    return render_template("group_members.html", user_members=user_members, group_members=group_members, owner_group_id=owner_group_id, money=format_money)


@app.route("/user/status")
def user_status():
    if not user_logged_in():
        return redirect("/user/login")
    user = fetch_user_basic(current_user_id())
    accounts, total_value = fetch_user_current_status(current_user_id())
    transactions = fetch_user_transactions(current_user_id())
    return render_template("owner_status.html", owner_type="User", user=user, group=None, accounts=accounts, total_value=total_value, transactions=transactions, back_url="/user/dashboard", money=format_money)


@app.route("/group/<int:owner_group_id>/status")
def group_status(owner_group_id):
    if not user_logged_in():
        return redirect("/user/login")
    if not is_group_representative(current_user_id(), owner_group_id) and not is_group_user_member(current_user_id(), owner_group_id):
        return redirect("/user/groups")
    group, accounts, total_value = fetch_group_current_status(owner_group_id)
    transactions = fetch_group_transactions(owner_group_id)
    return render_template("owner_status.html", owner_type="Group", user=None, group=group, accounts=accounts, total_value=total_value, transactions=transactions, back_url="/group/" + str(owner_group_id), money=format_money)


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    message = ""
    if request.method == "POST":
        admin_id = int(request.form["admin_id"])
        password = request.form["password"]
        status = verify_admin_login(admin_id, password)
        if status == "LOGIN_SUCCESS":
            session.clear()
            session["admin_id"] = admin_id
            return redirect("/admin/dashboard")
        message = status
    return render_template("admin_login.html", message=message)


@app.route("/admin/dashboard")
def admin_dashboard():
    if not admin_logged_in():
        return redirect("/admin/login")
    return render_template("admin_dashboard.html", admin_id=current_admin_id())


@app.route("/admin/transactions")
def admin_transactions():
    if not admin_logged_in():
        return redirect("/admin/login")
    return render_template("transactions.html", title="All Transactions", rows=list_all_transactions(), back_url="/admin/dashboard", money=format_money)


@app.route("/admin/currencies", methods=["GET", "POST"])
def admin_currencies():
    if not admin_logged_in():
        return redirect("/admin/login")
    message = ""
    if request.method == "POST":
        action = request.form["action"]
        currency_code = request.form["currency_code"]
        currency_name = request.form["currency_name"]
        exchange_rate_to_base = float(request.form["exchange_rate_to_base"])
        if action == "create":
            create_currency(currency_code, currency_name, exchange_rate_to_base)
            message = "Currency created."
        if action == "update":
            update_currency(currency_code, currency_name, exchange_rate_to_base)
            message = "Currency updated."
        if action == "delete":
            delete_currency(currency_code)
            message = "Currency deleted."
    return render_template("manage_currencies.html", rows=list_currencies(), message=message)


@app.route("/admin/countries", methods=["GET", "POST"])
def admin_countries():
    if not admin_logged_in():
        return redirect("/admin/login")
    message = ""
    if request.method == "POST":
        action = request.form["action"]
        country_name = request.form["country_name"]
        country_code = request.form["country_code"]
        outgoing_tax_rate = float(request.form["outgoing_tax_rate"])
        incoming_tax_rate = float(request.form["incoming_tax_rate"])
        if action == "save":
            upsert_country(country_code, country_name, outgoing_tax_rate, incoming_tax_rate)
            message = "Country saved."
        if action == "delete":
            delete_country(country_name)
            message = "Country deleted."
    return render_template("manage_countries.html", rows=list_countries(), message=message)


@app.route("/admin/geo-fees", methods=["GET", "POST"])
def admin_geo_fees():
    if not admin_logged_in():
        return redirect("/admin/login")
    message = ""
    if request.method == "POST":
        action = request.form["action"]
        sender_country_name = request.form["sender_country_name"]
        receiver_country_name = request.form["receiver_country_name"]
        fixed_fee_in_base = float(request.form["fixed_fee_in_base"])
        if action == "save":
            set_geo_fee_rule(sender_country_name, receiver_country_name, fixed_fee_in_base)
            message = "Geo fee rule saved."
        if action == "delete":
            delete_geo_fee_rule(sender_country_name, receiver_country_name)
            message = "Geo fee rule deleted."
    return render_template("manage_geo_fees.html", rows=list_geo_fee_rules(), countries=list_countries(), message=message)


@app.route("/admin/volume-tiers", methods=["GET", "POST"])
def admin_volume_tiers():
    if not admin_logged_in():
        return redirect("/admin/login")
    message = ""
    if request.method == "POST":
        action = request.form["action"]
        tier_id = int(request.form["tier_id"])
        threshold_in_base = float(request.form["threshold_in_base"])
        percentage_fee_rate = float(request.form["percentage_fee_rate"])
        if action == "save":
            set_volume_tier(tier_id, threshold_in_base, percentage_fee_rate)
            message = "Volume tier saved."
        if action == "delete":
            delete_volume_tier(tier_id)
            message = "Volume tier deleted."
    return render_template("manage_volume_tiers.html", rows=list_volume_tiers(), message=message)


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


if __name__ == "__main__":
    if "PORT" in os.environ:
        port = int(os.environ["PORT"])
    else:
        port = 5000
    app.run(host="0.0.0.0", port=port, debug=False)
