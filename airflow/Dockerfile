FROM apache/airflow:3.3.1

# dbt and Great Expectations live in their own virtual environment, with the SAME
# pinned versions as the tools image (requirements.txt at the project root).
COPY requirements.txt requirements-spark.txt /tmp/
RUN export PIP_USER=false \
    && python -m venv /home/airflow/venv-dbt-gx \
    && /home/airflow/venv-dbt-gx/bin/pip install --no-cache-dir --upgrade pip \
    && /home/airflow/venv-dbt-gx/bin/pip install --no-cache-dir -r /tmp/requirements.txt

# Java and the PostgreSQL JDBC driver (needed by Spark)
USER root
RUN apt-get update \
    && apt-get install -y --no-install-recommends default-jre-headless libpostgresql-jdbc-java \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*
USER airflow

# PySpark goes into the same virtual environment (pinned in requirements-spark.txt)
RUN export PIP_USER=false \
    && /home/airflow/venv-dbt-gx/bin/pip install --no-cache-dir -r /tmp/requirements-spark.txt
