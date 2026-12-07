from pathlib import Path

p = Path("docker-compose.yml")
s = p.read_text()

def replace_once(text, old, new):
    assert text.count(old) == 1, f"Pattern not found exactly once: {old!r}"
    return text.replace(old, new)

# 1. build our own image (Airflow + dbt + Great Expectations)
s = replace_once(s, "  image: apache/airflow:3.3.1\n",
                    "  build: .\n  image: pfe-radar-airflow:3.3.1\n")

# 2. environment variables for dbt and Great Expectations
s = replace_once(s, "    AIRFLOW_CONFIG: '/opt/airflow/config/airflow.cfg'\n",
                    "    AIRFLOW_CONFIG: '/opt/airflow/config/airflow.cfg'\n"
                    "    DBT_PROFILES_DIR: /opt/airflow/dbt_profiles\n"
                    "    WAREHOUSE_URL: postgresql+psycopg2://dbt_user:dbt_pass@pfe_radar_db:5432/pfe_radar\n")

# 3. share the project folders with the containers
s = replace_once(s, "    - ./plugins:/opt/airflow/plugins\n",
                    "    - ./plugins:/opt/airflow/plugins\n"
                    "    - ./dbt_profiles:/opt/airflow/dbt_profiles\n"
                    "    - ../pfe_radar:/opt/airflow/pfe_radar\n"
                    "    - ../quality:/opt/airflow/quality\n"
                    "    - ../contracts:/opt/airflow/contracts\n")

# 4. attach the Airflow services to the warehouse network too
s = replace_once(s, '  user: "${AIRFLOW_UID:-50000}:0"\n',
                    '  user: "${AIRFLOW_UID:-50000}:0"\n'
                    "  networks:\n    - default\n    - warehouse\n")

# 5. declare the warehouse network (created by the warehouse compose file)
s = replace_once(s, "volumes:\n  airflow-db-volume:\n",
                    "volumes:\n  airflow-db-volume:\n\n"
                    "networks:\n  warehouse:\n    name: ${WAREHOUSE_NETWORK:-pfe-radar_default}\n    external: true\n")

p.write_text(s)
print("docker-compose.yml patched")
