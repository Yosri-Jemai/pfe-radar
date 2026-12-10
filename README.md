# PFE Radar
 
**A data platform that turns scattered internship offers and application records into clean, trusted, always up-to-date insights.**
 
PFE Radar collects offers and applications, cleans and organizes them, checks their quality automatically, and produces ready-to-use tables that answer practical questions: *Which domains answer my applications? Where am I waiting? Which skills does the market ask for most?*
 
It runs end to end on a single laptop, and every part of it is automated, tested and reproducible.
 
---
 
## At a glance
 
| | |
|---|---|
| **The challenge** | Offers and applications are spread across emails, job portals and spreadsheets. There is no single, reliable view of what was sent, what is pending, which domains respond, or which skills matter. |
| **The solution** | An automated pipeline that loads the raw data, standardizes it, verifies it against written rules, analyses skill demand, and stops by itself when the data looks wrong. |
| **What you get** | Trusted business tables, a skill-demand ranking, a funnel per domain, and the guarantee that every change to the system is checked before it can cause damage. |
 
---
 
## What the platform delivers
 
1. **One trusted source of truth.** Offers and applications are stored in a single warehouse, organized in clear layers (raw, cleaned, business-ready).
2. **Ready-made business tables.** Offers with deadline tracking, applications with response times, and a funnel per domain.
3. **Skill-demand analysis.** For each domain, how many offers ask for each skill, with a ranking.
4. **Automatic quality control.** Written rules describe what valid data looks like. If data breaks a rule, the pipeline stops and reports exactly what is wrong, before bad numbers reach any report.
5. **Hands-off operation.** A scheduler runs the whole chain in the right order, with a retry on failure.
6. **Safe evolution.** Every code change is verified automatically on a clean machine before it is accepted.
 
---
 
## How it works
 
```mermaid
flowchart LR
    RAW["Raw data<br/>offers and applications"] --> STG["Clean and standardize"]
    STG --> MARTS["Business tables"]
    MARTS --> GATE{"Quality gate"}
    GATE -->|passes| SKILLS["Skill-demand analysis"]
    GATE -->|fails| STOP["Pipeline stops<br/>and reports the problem"]
    SKILLS --> OUT["Ready for reports<br/>and dashboards"]
    MARTS --> OUT
```
 
**In plain words, each run does five things, in order:**
 
1. **Load** the raw offers and applications into the warehouse.
2. **Transform** them: clean the text, fix types, link each application to its offer, and build the business tables.
3. **Test** the result with the checks built into the transformation tool.
4. **Verify** every table against its written contract. This is the quality gate: if anything is off, the run stops here.
5. **Analyse** skill demand, only on data that passed the gate.
 
The same chain is run by a scheduler (Airflow), by a single command, or inside a container, with identical results.
 
---
 
## The data it produces
 
| Table | One row per | What it tells you |
|---|---|---|
| `dim_offers` | Offer | Company, topic, domain, work mode, required skills, deadline, days left, whether the deadline passed |
| `fct_applications` | Application | Channel, status, dates, days to get an answer, whether it is still waiting |
| `fct_domain_funnel` | Domain | Offers, applications sent, interviews obtained, applications still open |
| `skill_demand` | Domain and skill | How many offers ask for the skill, its share of the domain's offers, its rank |
 
**Example questions it answers directly:**
 
```sql
-- Which domains turn applications into interviews?
select domain, applications_count, interviews_count
from analytics_marts.fct_domain_funnel
order by interviews_count desc;
 
-- What are the most requested skills in each domain?
select domain, skill, offers_count, rank_in_domain
from analytics_spark.skill_demand
where rank_in_domain <= 3
order by domain, rank_in_domain;
```
 
The repository ships with a small **fictional** sample dataset so everything can be run and demonstrated without any real or personal data.
 
---
 
## Built to be trusted: quality in four layers
 
Data problems are caught at the earliest possible point, by a different mechanism at each level.
 
| Layer | What it protects | How |
|---|---|---|
| **1. Contracts at build time** | The *shape* of each table | Every business table has an enforced contract (column names, types, required values). A table that does not match is simply not built. |
| **2. Built-in tests** | The *content* of the data | Unique identifiers, no missing keys, only allowed values, every application linked to an existing offer. |
| **3. Quality gate** | The final tables, independently | A separate checker reads written data contracts and validates the real tables. A failure stops the pipeline and prints the failing rule with sample bad values. |
| **4. Automatic checks on every change** | The *code* itself | Style and syntax checks, unit tests, and a full pipeline run on a brand-new database, on every push to the repository. |
 
**What happens when something goes wrong?** In a controlled test, one value in a final table was changed by hand to an invalid status. The transformation tool did not notice, but the quality gate did: it reported the rule, the number of bad rows and a sample value, the pipeline stopped, and the downstream analysis kept its previous good result instead of being overwritten with questionable data.
 
### One specification, many guarantees
 
New tables are defined by a short **specification file** (columns, types, rules). A generator turns it into the data contract and the transformation tool's schema, so the rules are written once and cannot drift apart. The automated checks verify that the specification, the generated files, the SQL model and the real data all agree.
 
```mermaid
flowchart LR
    SPEC["Table specification<br/>(YAML)"] --> GEN["Generator"]
    GEN --> CON["Data contract"]
    GEN --> SCH["Transformation schema<br/>with enforced contract"]
    CON --> GATE{"Quality gate"}
    SCH --> BUILD["Table build"]
    SQL["SQL logic"] --> BUILD
```
 
---
 
## Automation and reliability
 
- **Orchestration.** An Airflow pipeline chains five tasks: load, transform, test, quality gate, skill analysis. Each task retries once after a short delay, and a failure at the gate prevents everything after it from running.
- **Reproducible environment.** The tools are packaged in a multi-stage Docker image with pinned package versions, so the pipeline behaves the same on a laptop, on a server, or in the automated checks.
- **Continuous integration.** On every push, GitHub Actions runs: Python and SQL style checks, specification consistency checks, unit tests (data contracts and the Spark logic), then the **complete pipeline against a fresh PostgreSQL database inside the Docker image**.
- **Safe by default.** Secrets are never stored in the repository, and the container runs as a non-privileged user.
 
```mermaid
flowchart LR
    PUSH["Code change pushed"] --> CHECKS["Style, specification<br/>and unit tests"]
    CHECKS --> PIPE["Full pipeline run<br/>on a fresh database"]
    PIPE --> OK["Change accepted"]
```
 
---
 
## Technology choices
 
| Need | Tool | Why |
|---|---|---|
| Warehouse | PostgreSQL | Free, reliable, runs anywhere. The transformation layer is portable to cloud warehouses (Snowflake, BigQuery, ClickHouse) through adapters. |
| Transformation | dbt | Versioned SQL, dependency management, built-in tests and enforced table contracts. |
| Data quality | Great Expectations + YAML contracts | Human-readable rules, independent validation, a report for every run. |
| Large-scale processing | PySpark (local mode) | The skill analysis uses the same code that would run on a cluster. |
| Orchestration | Apache Airflow | Ordering, scheduling, retries, and a visual history of every run. |
| Packaging | Docker (multi-stage) | Identical environments everywhere. |
| Code quality | ruff, sqlfluff, pytest | Consistent style and automatic tests. |
| CI | GitHub Actions | Every change verified on a clean machine. |
 
---
 
## Repository tour
 
| Path | Content |
|---|---|
| `pfe_radar/` | The dbt project: sample data, models and tests |
| `specs/` | Table specifications, the source of truth for new tables |
| `tools/` | The generator that turns a specification into contract and schema |
| `contracts/` | Data contracts read by the quality gate |
| `quality/` | Quality checks and the pipeline script |
| `spark_jobs/` | The Spark skill-demand job |
| `airflow/` | Orchestration setup and the pipeline definition |
| `docker/`, `Dockerfile` | The packaged image that runs the pipeline |
| `tests/` | Unit tests |
| `.github/workflows/` | The automated checks |
 
---
 
## Scope, assumptions and limits
 
This is a deliberately compact reference implementation. Being explicit about what it is and is not:
 
- **Sample data.** The included dataset is fictional. Connecting real sources (files, APIs, forms) is the first integration step.
- **Batch, not real time.** Data is processed in scheduled runs. Near-real-time freshness is possible by running the incremental models more often. True streaming is out of scope.
- **Single machine.** Everything runs locally. Spark runs in local mode and PostgreSQL is a single instance. The code is written so that it can move to larger infrastructure.
- **No reporting layer yet.** The output is analysis-ready tables, ready to be connected to a dashboard tool.
- **Local credentials.** The database credentials in the configuration files are throw-away values for local use. A production setup would use a secrets manager and restricted accounts.
 
---