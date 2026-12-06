from datetime import datetime

from airflow.sdk import DAG
from airflow.providers.standard.operators.bash import BashOperator
from airflow.providers.standard.operators.python import PythonOperator


def make_message():
    message = "PFE Radar pipeline is alive"
    print(message)
    return message


def show_message(ti):
    received = ti.xcom_pull(task_ids="make_message")
    print(f"Message received from the previous task: {received}")


with DAG(
    dag_id="hello_pfe_radar",
    description="first DAG with BashOperator and PythonOperator",
    start_date=datetime(2026, 12, 1),
    schedule=None,
    catchup=False,
    tags=["pfe_radar", "day1"],
) as dag:

    start = BashOperator(
        task_id="start",
        bash_command='echo "Starting on $(hostname) at $(date)"',
    )

    make_msg = PythonOperator(task_id="make_message", python_callable=make_message)

    show_msg = PythonOperator(task_id="show_message", python_callable=show_message)

    finish = BashOperator(
        task_id="finish",
        bash_command='echo "Run date (logical): {{ ds }} - done"',
    )

    start >> make_msg >> show_msg >> finish
