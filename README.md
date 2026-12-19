# India Startup Ecosystem Intelligence

**An end-to-end data analytics engineering and interactive business intelligence project**

Built by **Siva Ranjan Dindugala** using Python, SQL Server, Pandas, SQLAlchemy, Plotly and Dash. The platform transforms a DPIIT startup-recognition dataset into validated analytical datasets, SQL serving tables and interactive decision-support views.

## Project at a glance

| Metric | Validated snapshot |
|---|---:|
| Source records | 250,034 |
| Silver records after exact deduplication | 250,033 |
| Financial-year cohorts | 11 |
| States and union territories | 36 |
| Industries | 56 |
| Approved recognition records | 232,855 |
| Cancelled | 2,914 |
| Expired | 14,264 |
| Approved share | 93.13% |

The figures describe **recognition records and status in the source snapshot**, not necessarily unique operating or successful businesses. FY 2026-27 is an incomplete reporting period.

## Dashboard showcase

An interactive analytics platform exploring 250,033 validated
startup recognition records across India.

### Executive Overview

National recognition KPIs, ecosystem growth trends and global filters.

![Executive Overview](docs/screenshots/executive-overview.png)

### Geographical Analysis

Interactive state-level mapping, regional concentration
and national benchmark comparisons.

![Geographical Analysis](docs/screenshots/geographical-analysis.png)

### Industry & Sector Analysis

Interactive Industry Universe visualization, sector distribution
and industry-level recognition performance.

![Industry and Sector Analysis](docs/screenshots/industry-sector.png)

<details>
<summary><strong>Geographical KPI Overview</strong></summary>

![Geographical Overview](docs/screenshots/geographical-overview.png)

</details>

<details>
<summary><strong>Startup Lifecycle</strong></summary>

Explore startup maturity, completed age, development stages
and recognition timing.

![Startup Lifecycle](docs/screenshots/startup-lifecycle.png)

</details>

<details>
<summary><strong>Recognition Status Analysis</strong></summary>

Explore approval, cancellation, expiry patterns
and non-approval diagnostics.

![Recognition Status](docs/screenshots/recognition-status.png)

</details>

<details>
<summary><strong>Growth & Trends</strong></summary>

Analyse annual recognition growth, YoY changes and CAGR
using completed financial-year cohorts.

![Growth and Trends](docs/screenshots/growth-trends.png)

</details>

<details>
<summary><strong>Project Documentation</strong></summary>

Explore the architecture, implementation journey,
data engineering methodology and performance optimization.

![Project Documentation](docs/screenshots/project-documentation.png)

</details>

## Business questions

- How is startup recognition distributed geographically and by industry?
- Which regions and industries differ from the national approval benchmark?
- How have recognition volumes changed across financial years?
- How do recognition status, incorporation timing, completed startup age and development stage vary across cohorts?
- How can a SQL-backed analytics application maintain responsive filtering while preserving accurate totals?

## Architecture

```mermaid
flowchart LR
    A["DPIIT / Dataful CSV"] --> B["Bronze: raw records"]
    A --> C["Pandas cleaning and quality checks"]
    C --> D["Feature engineering"]
    D --> E["Silver: validated analytical records"]
    E --> F["SQL Gold: views, dimensions and serving aggregates"]
    F --> G["SQLAlchemy connection pool + bounded caches"]
    G --> H["Dash / Plotly interactive dashboard"]
    E --> I["Gold refresh + reconciliation"]
    I --> F
```

- **Bronze:** Preserve source values and the original duplicate for traceability.
- **Silver:** Remove the exact duplicate; standardize fields, retain data-quality flags and derive dates, financial-year attributes, timing classifications and age features.
- **Gold:** Use dimensional lookup tables, analytical views, indexed aggregated serving tables and stored procedures. Refresh the serving layer with post-refresh validation and transaction controls.
- **Application:** Dash and Plotly provide interactive filtering and visualizations. SQLAlchemy connection reuse and bounded process-local caching reduce repeated computation.

## Dashboard modules

| Module | Analytical focus |
|---|---|
| Executive overview | National recognition KPIs, cohort summaries and filters |
| Geography | State and city concentrations, national benchmark comparison and interactive India map |
| Industry and sector | Industry/sector distribution, selection and recognition outcomes |
| Lifecycle | Completed age, development stage and incorporation timing |
| Recognition status | Approval, cancellation and expiry distributions |
| Growth and trends | Annual recognition volumes and year-over-year changes |
| Project documentation | Architecture, methodology and technical implementation |

## Data engineering and quality controls

- Source-to-target record reconciliation and duplicate checks.
- Quality flags for irregular city values and incorporation dates requiring review.
- Recognition status reconciliation, percentage validation and national benchmark checks.
- Completed startup-age calculation at financial-year end, rather than relying only on calendar-year differences.
- Database inventory: **3 schemas, 13 tables, 10 views, 3 stored procedures and 6 explicitly scripted indexes**.
- Gold refresh CLI supports dry-run rollback and permanent commit.
- In local pipeline testing: **15/15 validation checks passed**, a controlled rollback-marker test confirmed failure recovery, and a permanent refresh completed successfully.

## Performance engineering

A local warmed-connection benchmark measured data retrieval for five executive overview scenarios. Each scenario was invoked once without its cached result and once with it.

| Scenario | Uncached | Cached |
|---|---:|---:|
| National | 241.225 ms | 0.289 ms |
| Financial year | 312.947 ms | 0.227 ms |
| State | 167.001 ms | 0.242 ms |
| Combined filters | 298.093 ms | 0.345 ms |
| Empty result | 124.894 ms | 0.180 ms |
| **Arithmetic mean** | **228.832 ms** | **0.257 ms** |

The mean cached retrieval time was approximately **99.89% lower** in this five-scenario local run. These are application data-layer measurements, not end-to-end browser latency or production service-level guarantees. The benchmark is reproducible through `dashboard_performance_optimization.ipynb`.

Other optimizations include indexed Gold serving aggregates, static GeoJSON compression by removing unused properties and compact serialization (approximately 45.39% smaller file), partial page updates, and map-mode persistence.

## Technology stack

Python 3.11 • Pandas • NumPy • SQL Server / T-SQL • pyodbc • SQLAlchemy • Plotly • Dash • Dash Bootstrap Components • Jupyter • Git

## Repository structure

```text
dashboard/                              Application, views, assets and callbacks
notebooks/                              Data exploration, cleaning, features, SQL analytics
sql/database_schema_export.sql          SQL Server object definitions
data/README.md                          Dataset source and local directory instructions
docs/SETUP.md                           Clean-install and verification guide
docs/screenshots/                       Dashboard visual previews
load_data.py                            Validated initial Bronze/Silver CSV loader
refresh_gold.py                         Transactional Gold refresh pipeline
prepare_map_asset.py                    Optimized GeoJSON generation
dashboard_performance_optimization.ipynb  Data retrieval benchmark
tests/                                  Loader checks
test_*.py                               Dashboard and SQL validation scripts
requirements.txt                        Application dependencies
requirements-dev.txt                    Additional notebook/test dependencies
```

## Run locally

See **[SETUP.md](docs/SETUP.md)** for the complete workflow, including environment creation, dataset acquisition, database creation, safe initial loading, Gold refresh, and startup.

Once a populated compatible database is available:

```powershell
python -m pip install -r requirements.txt
python dashboard/app.py
```

Open **http://127.0.0.1:8050/**.

The setup is designed for Windows with local SQL Server Express and Windows Integrated Authentication. A fresh full installation has not yet been independently verified; see the documented verification steps. No public live service is assumed.

## Data and geographic attribution

- **Dataset:** DPIIT (Government of India), startup recognition details, November 2026 snapshot, via [Dataful](https://dataful.in/datasets/15737/). See [Data sources](data/README.md). Neither raw nor processed individual-level CSV data is included; obtain the data under its provider's terms.
- **Map:** geoBoundaries / DataMeet India community; [geographic attribution](dashboard/assets/maps/ATTRIBUTION.md), including source license and project modifications. Geographic boundaries are for analytical visualization, not an authoritative survey.

## Validation and limitations

The working local project was tested against the documented snapshot; selected performance results and reconciliation outcomes above are from that local environment. The original SQL analytics notebooks include exploratory DDL, troubleshooting, and table-reload operations. They are provided as a record of development, **not** as automatic database installers. The safe setup workflow uses the exported schema, the cleaned/engineered CSVs, the dedicated loader, and the Gold refresh CLI. The released notebooks omit saved execution outputs.

Different dataset snapshots, revised source schemas and production hosting would require further validation and deployment-specific configuration.

---

**Author:** Siva Ranjan Dindugala · Senior Data Analyst  
Portfolio project showcasing data preparation, SQL modeling, transactional data quality, analytical visualization and performance engineering.



**Professional Portfolio:** [Siva Ranjan Dindugala](https://professional-portfolio-hphr.onrender.com/)