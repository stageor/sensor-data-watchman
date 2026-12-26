from datetime import timedelta

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

# python and dbt for this project, see airflow_image/Dockerfile
tools = "/home/airflow/tools/bin/"

# airflow starts one run for each day, oldest day first
# {{ ds }} is date of this day, airflow puts it in
with DAG(
    dag_id="watchman",
    schedule="@daily",
    start_date=pendulum.datetime(2013, 3, 27),
    # last practice day is 26 april. on 27 april no files come, so this run must fail
    end_date=pendulum.datetime(2013, 4, 27),
    # data is from past, so airflow must catch up all these days
    catchup=True,
    # one day after other, never two at same time
    max_active_runs=1,
    default_args={
        "cwd": "/opt/project",
        # when something fails, try one more time
        "retries": 1,
        "retry_delay": timedelta(seconds=10),
    },
) as watchman:
    files_came = BashOperator(
        task_id="files_came",
        bash_command=tools + "python files_came.py {{ ds }} practice",
    )
    load_files = BashOperator(
        task_id="load_files",
        bash_command=tools + "python load_day.py {{ ds }} practice",
    )
    check_rows = BashOperator(
        task_id="check_rows",
        cwd="/opt/project/checks",
        bash_command=tools + "dbt build --target practice",
    )
    report_day = BashOperator(
        task_id="report_day",
        bash_command=tools + "python report_day.py {{ ds }} practice",
    )

    files_came >> load_files >> check_rows >> report_day
