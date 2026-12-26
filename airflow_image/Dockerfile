FROM apache/airflow:slim-3.4.1-python3.13

# airflow and dbt want different versions of same packages
# so dbt gets its own python folder, then they do not fight
RUN python -m venv /home/airflow/tools \
    && /home/airflow/tools/bin/pip install --no-cache-dir \
        dbt-core==1.12.8 \
        dbt-postgres==1.11.0 \
        "psycopg[binary]==3.3.11"
