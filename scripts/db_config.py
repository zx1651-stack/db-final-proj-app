import os


def get_env_value(primary_name, fallback_name, default_value):
    if primary_name in os.environ:
        value = os.environ[primary_name].strip().strip('"')
        if value != "":
            return value

    if fallback_name in os.environ:
        value = os.environ[fallback_name].strip().strip('"')
        if value != "":
            return value

    return default_value


DB_HOST = get_env_value("DB_HOST", "MYSQLHOST", "127.0.0.1")
DB_PORT = int(get_env_value("DB_PORT", "MYSQLPORT", "3306"))
DB_USER = get_env_value("DB_USER", "MYSQLUSER", "root")
DB_PASSWORD = get_env_value("DB_PASSWORD", "MYSQLPASSWORD", "1234")
DB_NAME = get_env_value("DB_NAME", "MYSQLDATABASE", "milestone3_db")
