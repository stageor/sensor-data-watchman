import os

import psycopg

# real data, practice, exam and tests live in separate databases with same tables
database_names = {
    "real": "watchman",
    "practice": "practice",
    "exam": "exam",
    "test": "test",
}


# 5434 is door of database inside docker, see compose.yaml
def open_database(data_name="real"):
    host = os.environ.get("DATABASE_HOST", "127.0.0.1")
    port = os.environ.get("DATABASE_PORT", "5434")
    database_name = database_names[data_name]
    return psycopg.connect(f"host={host} port={port} user=watchman dbname={database_name}")


def make_database(data_name):
    database_name = database_names[data_name]
    database = open_database("real")
    # new database can not be made in middle of other work, so each command is saved at once
    database.autocommit = True
    found = database.execute("select 1 from pg_database where datname = %s", [database_name]).fetchone()
    if found is None:
        database.execute(f"create database {database_name}")
    database.close()
