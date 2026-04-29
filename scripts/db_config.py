import os
import sys


def get_env_value(name, default_value):
    if name in os.environ:
        value = os.environ[name].strip()
        if value != "":
            return value
    return default_value


DB_HOST = get_env_value("DB_HOST", "127.0.0.1")
DB_PORT = int(get_env_value("DB_PORT", "3306"))
DB_NAME = get_env_value("DB_NAME", "milestone3_db")

_configured_user = get_env_value("DB_USER", "root")
_configured_password = get_env_value("DB_PASSWORD", "1234")


def is_database_setup_program():
    program_name = os.path.basename(sys.argv[0]).lower()
    setup_programs = {
        "setup_database.py",
        "apply_database_security.py",
        "init_db.py",
        "seed_base_data.py",
        "main.py",
    }
    return program_name in setup_programs


if is_database_setup_program():
    DB_USER = _configured_user
    DB_PASSWORD = _configured_password
else:
    if _configured_user.lower() == "root":
        DB_USER = "finance_app"
        DB_PASSWORD = "app_password_123"
    else:
        DB_USER = _configured_user
        DB_PASSWORD = _configured_password
