FROM apache/airflow:3.3.1

RUN export PIP_USER=false \
    && python -m venv /home/airflow/venv-dbt-gx \
    && /home/airflow/venv-dbt-gx/bin/pip install --no-cache-dir --upgrade pip \
    && /home/airflow/venv-dbt-gx/bin/pip install --no-cache-dir \
        dbt-core dbt-postgres great_expectations psycopg2-binary sqlalchemy pyyaml

# Global Installations
USER root
RUN apt-get update \
    && apt-get install -y --no-install-recommends default-jre-headless libpostgresql-jdbc-java \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

USER airflow
RUN export PIP_USER=false \
    && /home/airflow/venv-dbt-gx/bin/pip install --no-cache-dir pyspark
