# NYC Taxi Data Explorer with Marimo

A hands-on learning journey through NYC Taxi & Limousine Commission (TLC) trip data using [Marimo](https://marimo.io/) reactive notebooks.

![Marimo reactive dependency graph](data/docs/screenshots/marimo-dag.png)

## The Data

NYC TLC publishes trip records for:

| Dataset         | Description                                       | Key Fields                                       |
| --------------- | ------------------------------------------------- | ------------------------------------------------ |
| **Yellow Taxi** | Iconic NYC yellow cabs, street hail               | Fares, tips, meter data                          |
| **Green Taxi**  | Boro taxis (outer boroughs + upper Manhattan)     | Same as yellow, restricted pickup zones          |
| **FHV**         | For-Hire Vehicles (traditional livery, black car) | Basic trip info, base codes                      |
| **HVFHS**       | High-Volume FHV (Uber, Lyft, Via, Juno)           | Rich data: fares, tips, shared rides, driver pay |

### Analysis: NYC Congestion Pricing

The MTA's Congestion Relief Zone pricing went into effect **January 5, 2025**. This dataset captures one of the first comprehensive views of its impact on taxi and rideshare patterns.

## Repository Structure

```text
nyc-taxi-marimo/
├── notebooks/
│   ├── 01_marimo_fundamentals.py
│   ├── 02_data_loading.py
│   ├── 03_yellow_green_eda.py
│   ├── 04_hvfhs_deep_dive.py
│   └── 05_summary.py
├── utils/
├── data/
└── docker/
```

## Getting Started

### Prerequisites

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) 0.5+ (recommended) or pip

### Installation

```bash
# Clone the repository
git clone https://github.com/ettysekhon/nyc-taxi-marimo.git
cd nyc-taxi-marimo

# Install dependencies with uv
uv sync

# Or with pip
pip install -e .
```

### Running Notebooks

```bash
# Run a specific notebook
uv run marimo edit notebooks/01_marimo_fundamentals.py

# Or run all notebooks in a directory
uv run marimo edit notebooks/
```

### Quick Commands (Makefile)

```bash
make install      # Install dependencies
make notebook     # Open notebook selector
make nb-01        # Run notebook 01 directly
make docker-up    # Start Docker environment
make export       # Export all notebooks to HTML
```

## Known Issues

### HTTP 403 on TLC Parquet URLs

DuckDB's `read_parquet()` may fail with `HTTP 403` when loading directly from CloudFront URLs:

<https://d37ci6vzurychx.cloudfront.net/trip-data/fhvhv_tripdata_2025-01.parquet>

**Workarounds:**

1. Download files locally first, then read from `data/` directory
2. Use `curl` with a browser User-Agent to download:

   ```bash
   curl -A "Mozilla/5.0" -O https://d37ci6vzurychx.cloudfront.net/trip-data/fhvhv_tripdata_2025-01.parquet
   ```

3. Configure DuckDB httpfs before querying:

   ```python
   conn.execute("""
       INSTALL httpfs; LOAD httpfs;
       SET http_keep_alive = false;
   """)
   ```

## Data Sources

- [TLC Trip Record Data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page)
- [Taxi Zone Shapefiles](https://data.cityofnewyork.us/Transportation/NYC-Taxi-Zones/d3c5-ddgc)
- [Data Dictionaries](data/docs/)

## Tech Stack

- **[Marimo](https://marimo.io/)** — Reactive Python notebooks
- **[DuckDB](https://duckdb.org/)** — In-process analytical database
- **[Polars](https://pola.rs/)** — Fast DataFrame library
- **[Plotly](https://plotly.com/python/)** — Interactive visualisations
- **[GeoPandas](https://geopandas.org/)** — Geospatial data handling
- **[H3](https://h3geo.org/)** — Hexagonal hierarchical spatial index
- **[Folium](https://python-visualization.github.io/folium/)** — Leaflet maps in Python
