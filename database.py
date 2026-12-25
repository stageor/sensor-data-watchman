import os

import psycopg


# 5434 is door of database inside docker, see compose.yaml
def open_database():
    host = os.environ.get("DATABASE_HOST", "127.0.0.1")
    port = os.environ.get("DATABASE_PORT", "5434")
    return psycopg.connect(f"host={host} port={port} user=watchman dbname=watchman")
