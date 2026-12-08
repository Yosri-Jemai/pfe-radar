from datetime import datetime, timedelta

from airflow.sdk import DAG
from airflow.providers.standard.operators.bash import BashOperator

DBT_BIN = "/home/airflow/venv-dbt-gx/bin/dbt"
PYTHON_BIN = "/home/airflow/venv-dbt-gx/bin/python"
DBT_DIR = "/opt/airflow/pfe_radar"

default_args = {"retries": 1, "retry_delay": timedelta(seconds=20)}

with DAG(
    dag_id="pfe_radar_pipeline",
    description="dbt seed, run, test, then the Great Expectations quality gate",
    start_date=datetime(2026, 12, 1),
    schedule=None,
    catchup=False,
    default_args=default_args,
    tags=["pfe_radar", "week3"],
) as dag:

    dbt_seed = BashOperator(
        task_id="dbt_seed",
        bash_command=f"cd {DBT_DIR} && {DBT_BIN} seed",
    )

    dbt_run = BashOperator(
        task_id="dbt_run",
        bash_command=f"cd {DBT_DIR} && {DBT_BIN} run",
    )

    dbt_test = BashOperator(
        task_id="dbt_test",
        bash_command=f"cd {DBT_DIR} && {DBT_BIN} test",
    )

    gx_checkpoint = BashOperator(
        task_id="gx_checkpoint",
        bash_command=f"{PYTHON_BIN} /opt/airflow/quality/run_checkpoint.py",
    )

    spark_skill_demand = BashOperator(
        task_id="spark_skill_demand",
        bash_command=f"{PYTHON_BIN} /opt/airflow/spark_jobs/skill_demand.py",
    )

    dbt_seed >> dbt_run >> dbt_test >> gx_checkpoint >> spark_skill_demand
