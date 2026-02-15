"""
NYC Taxi Marimo - Notebook 02: Data Loading & Schema Discovery

This notebook uses DuckDB to query parquet and setup efficient data loading patterns for later.

Run: `uv run marimo edit notebooks/02_data_loading.py`

Sources:
    - Yellow: https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2025-01.parquet
    - Green: https://d37ci6vzurychx.cloudfront.net/trip-data/green_tripdata_2025-01.parquet
    - FHV: https://d37ci6vzurychx.cloudfront.net/trip-data/fhv_tripdata_2025-01.parquet
    - FHVHV: https://d37ci6vzurychx.cloudfront.net/trip-data/fhvhv_tripdata_2025-01.parquet

Documentation:
    - DuckDB Parquet: https://duckdb.org/docs/data/parquet/overview
    - Marimo + DuckDB: https://docs.marimo.io/guides/working_with_data/sql/

"""

import marimo

__generated_with = "0.19.5"
app = marimo.App(width="medium")


@app.cell
def _():
    import duckdb
    import marimo as mo
    import polars as pl

    return duckdb, mo, pl


@app.cell
def _():
    from utils.data_urls import BASE_URL, TRIP_TYPES, build_trip_url

    URLS = {
        "yellow": build_trip_url("yellow", 2025, 1),
        "green": build_trip_url("green", 2025, 1),
        "fhv": build_trip_url("fhv", 2025, 1),
        "fhvhv": build_trip_url("fhvhv", 2025, 1),
    }
    return BASE_URL, TRIP_TYPES, URLS


@app.cell
def _(duckdb):
    conn = duckdb.connect()
    return (conn,)


@app.cell
def _(URLS, conn, mo):
    yellow_schema = conn.execute(f"""
        DESCRIBE SELECT * FROM read_parquet('{URLS["yellow"]}')
    """).pl()

    mo.vstack(
        [
            mo.md("### Yellow Taxi Schema"),
            yellow_schema,
        ]
    )
    return (yellow_schema,)


@app.cell
def _(URLS, conn, mo):
    green_schema = conn.execute(f"""
        DESCRIBE SELECT * FROM read_parquet('{URLS["green"]}')
    """).pl()

    mo.vstack(
        [
            mo.md("### Green Taxi Schema"),
            mo.md("*Note: `lpep_pickup_datetime` vs yellow's `tpep_pickup_datetime`*"),
            green_schema,
        ]
    )
    return (green_schema,)


@app.cell
def _(URLS, conn, mo):
    fhv_schema = conn.execute(f"""
        DESCRIBE SELECT * FROM read_parquet('{URLS["fhv"]}')
    """).pl()

    mo.vstack(
        [
            mo.md("### FHV Schema"),
            mo.md("*Note: No fare fields - FHV bases don't report pricing*"),
            fhv_schema,
        ]
    )
    return (fhv_schema,)


@app.cell
def _(URLS, conn, mo):
    hvfhs_schema = conn.execute(f"""
        DESCRIBE SELECT * FROM read_parquet('{URLS["fhvhv"]}')
    """).pl()

    mo.vstack(
        [
            mo.md("### HVFHS Schema (Uber, Lyft, Via)"),
            mo.md("""
        Key fields:
        - `hvfhs_license_num`: HV0003=Uber, HV0005=Lyft, HV0004=Via
        - `base_passenger_fare`, `tips`, `driver_pay`: Detailed pricing
        - `shared_request_flag`, `shared_match_flag`: Pool rides
        - `cbd_congestion_fee`: Congestion pricing
        """),
            hvfhs_schema,
        ]
    )
    return (hvfhs_schema,)


@app.cell
def _(fhv_schema, green_schema, hvfhs_schema, mo, pl, yellow_schema):
    yellow_cols = set(yellow_schema["column_name"].to_list())
    green_cols = set(green_schema["column_name"].to_list())
    fhv_cols = set(fhv_schema["column_name"].to_list())
    hvfhs_cols = set(hvfhs_schema["column_name"].to_list())

    # All unique columns
    all_cols = sorted(yellow_cols | green_cols | fhv_cols | hvfhs_cols)

    # Build comparison
    comparison = pl.DataFrame(
        {
            "field": all_cols,
            "yellow": ["Y" if c in yellow_cols else "" for c in all_cols],
            "green": ["Y" if c in green_cols else "" for c in all_cols],
            "fhv": ["Y" if c in fhv_cols else "" for c in all_cols],
            "hvfhs": ["Y" if c in hvfhs_cols else "" for c in all_cols],
        }
    )

    mo.vstack(
        [
            mo.md("### Schema Comparison"),
            comparison,
        ]
    )
    return


@app.cell
def _(URLS, conn, mo, pl):
    counts = {}
    for trip_type, url in URLS.items():
        result = conn.execute(f"SELECT COUNT(*) as cnt FROM read_parquet('{url}')").fetchone()
        counts[trip_type] = result[0]

    counts_df = pl.DataFrame(
        {
            "trip_type": list(counts.keys()),
            "record_count": list(counts.values()),
        }
    )

    mo.vstack(
        [
            mo.md("### Record Counts (January 2025)"),
            counts_df,
        ]
    )
    return


@app.cell
def _(URLS, conn):
    yellow_sample = conn.execute(f"""
        SELECT * FROM read_parquet('{URLS["yellow"]}') LIMIT 1000
    """).pl()

    yellow_sample
    return (yellow_sample,)


@app.cell
def _(mo, yellow_sample):
    min_pickup = yellow_sample["tpep_pickup_datetime"].min()
    max_pickup = yellow_sample["tpep_pickup_datetime"].max()
    null_count = yellow_sample["tpep_pickup_datetime"].null_count()

    mo.md(f"""
    ### Date Range Check

    - **Earliest pickup**: {min_pickup}
    - **Latest pickup**: {max_pickup}
    - **Null timestamps**: {null_count}
    """)
    return


@app.cell
def _(URLS, conn, mo):
    cbd_distribution = conn.execute(f"""
        SELECT 
            cbd_congestion_fee,
            COUNT(*) as trips,
            ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) as pct
        FROM read_parquet('{URLS["yellow"]}')
        GROUP BY cbd_congestion_fee
        ORDER BY trips DESC
    """).pl()

    mo.vstack(
        [
            mo.md("### CBD Congestion Fee Distribution (Yellow Taxi)"),
            mo.md("*NULL = no fee recorded, 0 = explicit $0 fee, >0 = actual fee*"),
            cbd_distribution,
        ]
    )
    return


@app.cell
def _(URLS, conn, mo, pl):
    # Yellow
    yellow_cbd = conn.execute(f"""
        SELECT 'yellow' as type, cbd_congestion_fee, COUNT(*) as trips
        FROM read_parquet('{URLS["yellow"]}')
        WHERE cbd_congestion_fee IS NOT NULL AND cbd_congestion_fee > 0
        GROUP BY cbd_congestion_fee
    """).pl()

    # HVFHS
    hvfhs_cbd = conn.execute(f"""
        SELECT 'hvfhs' as type, cbd_congestion_fee, COUNT(*) as trips
        FROM read_parquet('{URLS["fhvhv"]}')
        WHERE cbd_congestion_fee IS NOT NULL AND cbd_congestion_fee > 0
        GROUP BY cbd_congestion_fee
    """).pl()

    combined_cbd = pl.concat([yellow_cbd, hvfhs_cbd])

    mo.vstack(
        [
            mo.md("### Congestion Fees by Trip Type (non-zero only)"),
            mo.md("*Yellow/Green: $0.75, HVFHS: $1.50*"),
            combined_cbd,
        ]
    )
    return


@app.cell
def _(mo):
    data_selectors = mo.ui.dictionary(
        {
            "trip_type": mo.ui.dropdown(
                options=["yellow", "green", "fhv", "fhvhv"],
                value="yellow",
                label="Trip type",
            ),
            "year": mo.ui.dropdown(
                options=["2024", "2025"],
                value="2025",
                label="Year",
            ),
            "month": mo.ui.dropdown(
                options=[str(m) for m in range(1, 13)],
                value="1",
                label="Month",
            ),
            "sample_size": mo.ui.slider(
                start=100,
                stop=5000,
                step=100,
                value=1000,
                label="Sample size",
            ),
        }
    )

    mo.hstack(
        [
            data_selectors["trip_type"],
            data_selectors["year"],
            data_selectors["month"],
            data_selectors["sample_size"],
        ],
        gap=1,
    )
    return (data_selectors,)


@app.cell
def _(BASE_URL, TRIP_TYPES, data_selectors, mo):
    _trip_type = data_selectors.value["trip_type"]
    _year = data_selectors.value["year"]
    _month = data_selectors.value["month"].zfill(2)

    # Global so downstream cells can use it
    dynamic_url = f"{BASE_URL}/{TRIP_TYPES[_trip_type]}_{_year}-{_month}.parquet"

    mo.md(f"**URL**: `{dynamic_url}`")
    return (dynamic_url,)


@app.cell
def _(conn, dynamic_url, mo):
    try:
        _schema = conn.execute(f"""
            DESCRIBE SELECT * FROM read_parquet('{dynamic_url}')
        """).pl()

        output = mo.vstack(
            [
                mo.md(f"### Schema ({len(_schema)} columns)"),
                _schema,
            ]
        )
    except Exception as e:
        output = mo.callout(
            mo.md(f"**Error loading data**: {str(e)[:200]}"),
            kind="danger",
        )

    output
    return


@app.cell
def _(conn, data_selectors, dynamic_url, mo):
    _sample_size = data_selectors.value["sample_size"]

    try:
        _sample = conn.execute(f"""
            SELECT * FROM read_parquet('{dynamic_url}') LIMIT {_sample_size}
        """).pl()

        output_sample = mo.vstack(
            [
                mo.md(f"### Sample Data ({len(_sample)} rows, {len(_sample.columns)} columns)"),
                _sample,
            ]
        )
    except Exception as e:
        output_sample = mo.callout(
            mo.md(f"**Error loading sample**: {str(e)[:200]}"),
            kind="danger",
        )

    output_sample
    return


@app.cell
def _(URLS, conn, mo):
    import time as _time

    # Full load
    _start = _time.time()
    _full = conn.execute(f"""
        SELECT * FROM read_parquet('{URLS["yellow"]}') LIMIT 10000
    """).pl()
    _full_time = _time.time() - _start

    # Pruned load
    _start = _time.time()
    _pruned = conn.execute(f"""
        SELECT tpep_pickup_datetime, PULocationID, fare_amount, cbd_congestion_fee
        FROM read_parquet('{URLS["yellow"]}') LIMIT 10000
    """).pl()
    _pruned_time = _time.time() - _start

    mo.md(f"""
    ### Column Pruning (Projection Pushdown) Performance

    | Load Type | Columns | Time |
    |-----------|---------|------|
    | Full (SELECT *) | {len(_full.columns)} | {_full_time:.3f}s |
    | Pruned (4 cols) | {len(_pruned.columns)} | {_pruned_time:.3f}s |

    *Select only the columns you need.*
    """)
    return


@app.cell
def _(URLS, conn, mo):
    # Filter for trips after congestion pricing started (Predicate pushdown - filter at source)
    post_congestion_sample = conn.execute(f"""
        SELECT 
            tpep_pickup_datetime,
            PULocationID,
            fare_amount,
            cbd_congestion_fee
        FROM read_parquet('{URLS["yellow"]}')
        WHERE tpep_pickup_datetime >= '2025-01-05'
        LIMIT 1000
    """).pl()

    mo.vstack(
        [
            mo.md("### Filtered Data (Predicate pushdown) - Post Congestion Pricing"),
            mo.md(f"*{len(post_congestion_sample)} rows where pickup >= Jan 5, 2025*"),
            post_congestion_sample,
        ]
    )
    return


@app.cell
def _(BASE_URL, conn, mo):
    # Build URLs for Q4 2024
    _q4_urls = [f"{BASE_URL}/yellow_tripdata_2024-{str(m).zfill(2)}.parquet" for m in [10, 11, 12]]

    # Query across all three months
    q4_sample = conn.execute(f"""
        SELECT 
            tpep_pickup_datetime,
            fare_amount
        FROM read_parquet({_q4_urls})
        LIMIT 1000
    """).pl()

    mo.vstack(
        [
            mo.md("### Multi-Month Loading (Q4 2024)"),
            mo.md("*Loaded from 3 files: Oct, Nov, Dec 2024*"),
            q4_sample,
        ]
    )
    return


@app.cell
def _(BASE_URL, TRIP_TYPES, duckdb, pl):
    def load_trip_data(
        trip_type: str,
        year: int,
        month: int,
        columns: list[str] | None = None,
        sample_size: int | None = None,
        where_clause: str | None = None,
    ) -> pl.DataFrame:
        url = f"{BASE_URL}/{TRIP_TYPES[trip_type]}_{year}-{str(month).zfill(2)}.parquet"

        select_clause = ", ".join(columns) if columns else "*"
        query = f"SELECT {select_clause} FROM read_parquet('{url}')"

        if where_clause:
            query += f" WHERE {where_clause}"

        if sample_size:
            query += f" LIMIT {sample_size}"

        # Fresh connection to avoid state issues
        _conn = duckdb.connect()
        return _conn.execute(query).pl()

    return (load_trip_data,)


@app.cell
def _(load_trip_data, mo):
    test_df = load_trip_data(
        "yellow",
        2025,
        1,
        columns=["tpep_pickup_datetime", "fare_amount", "cbd_congestion_fee"],
        sample_size=100,
        where_clause="cbd_congestion_fee > 0",
    )

    mo.vstack(
        [
            mo.md("### Test: load_trip_data() function"),
            mo.md(f"*{len(test_df)} trips with CBD fee > 0*"),
            test_df,
        ]
    )
    return


@app.cell
def _(URLS, conn, mo):
    null_check = conn.execute(f"""
        SELECT 
            COUNT(*) as total_rows,
            COUNT(*) - COUNT(tpep_pickup_datetime) as null_pickup,
            COUNT(*) - COUNT(tpep_dropoff_datetime) as null_dropoff,
            COUNT(*) - COUNT(PULocationID) as null_pu_location,
            COUNT(*) - COUNT(DOLocationID) as null_do_location,
            COUNT(*) - COUNT(fare_amount) as null_fare
        FROM read_parquet('{URLS["yellow"]}')
    """).pl()

    mo.vstack(
        [
            mo.md("### Null Value Check (Yellow Taxi Jan 2025)"),
            null_check,
        ]
    )
    return


@app.cell
def _(URLS, conn, mo):
    invalid_locations = conn.execute(f"""
        SELECT 
            'Pickup' as location_type,
            COUNT(*) as invalid_count
        FROM read_parquet('{URLS["yellow"]}')
        WHERE PULocationID < 1 OR PULocationID > 265
    
        UNION ALL
    
        SELECT 
            'Dropoff' as location_type,
            COUNT(*) as invalid_count
        FROM read_parquet('{URLS["yellow"]}')
        WHERE DOLocationID < 1 OR DOLocationID > 265
    """).pl()

    mo.vstack(
        [
            mo.md("### Invalid Location IDs"),
            invalid_locations,
        ]
    )
    return


@app.cell
def _(URLS, conn, mo):
    duration_check = conn.execute(f"""
        SELECT 
            CASE 
                WHEN duration_mins < 0 THEN 'Negative'
                WHEN duration_mins < 1 THEN 'Under 1 min'
                WHEN duration_mins > 1440 THEN 'Over 24 hours'
                ELSE 'Valid'
            END as duration_category,
            COUNT(*) as trip_count
        FROM (
            SELECT 
                EXTRACT(EPOCH FROM (tpep_dropoff_datetime - tpep_pickup_datetime)) / 60 as duration_mins
            FROM read_parquet('{URLS["yellow"]}')
        )
        GROUP BY 1
        ORDER BY trip_count DESC
    """).pl()

    mo.vstack(
        [
            mo.md("### Trip Duration Validity"),
            duration_check,
        ]
    )
    return


@app.cell
def _(URLS, conn, mo):
    fare_check = conn.execute(f"""
        SELECT 
            CASE 
                WHEN fare_amount < 0 THEN 'Negative'
                WHEN fare_amount = 0 THEN 'Zero'
                WHEN fare_amount > 1000 THEN 'Over $1000'
                ELSE 'Valid'
            END as fare_category,
            COUNT(*) as trip_count,
            ROUND(AVG(fare_amount), 2) as avg_fare
        FROM read_parquet('{URLS["yellow"]}')
        GROUP BY 1
        ORDER BY trip_count DESC
    """).pl()

    mo.vstack(
        [
            mo.md("### Fare Amount Sanity Check"),
            fare_check,
        ]
    )
    return


if __name__ == "__main__":
    app.run()
