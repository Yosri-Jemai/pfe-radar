FROM apache/airflow:3.3.1

# dbt and Great Expectations live in their own virtual environment,
# so they cannot conflict with Airflow's own Python packages.
RUN export PIP_USER=false \
    && python -m venv /home/airflow/venv-dbt-gx \
    && /home/airflow/venv-dbt-gx/bin/pip install --no-cache-dir --upgrade pip \
    && /home/airflow/venv-dbt-gx/bin/pip install --no-cache-dir \
        dbt-core dbt-postgres great_expectations psycopg2-binary sqlalchemy pyyaml
