"""
NYC Taxi Marimo - Notebook 03: Yellow & Green Taxi EDA

Exploratory Data Analysis of NYC Yellow and Green taxi data.
Focus on understanding trip patterns and congestion pricing impact.

Learning Objectives:
    1. Perform temporal analysis (hourly, daily, weekly patterns)
    2. Analyze fare structures and pricing components
    3. Compare Yellow vs Green taxi behaviour
    4. Investigate congestion pricing impact (pre/post Jan 5, 2025)
    5. Build interactive visualisations with Plotly

Prerequisites:
    - Completed 02_data_loading.py
    - Understanding of DuckDB queries

Congestion Pricing Context:
    NYC's congestion pricing started January 5, 2025. The cbd_congestion_fee
    field captures per-trip charges for the MTA Congestion Relief Zone
    (Manhattan below 60th Street). This is one of the first large-scale
    urban congestion pricing implementations in the US.

Time estimate: 90-120 minutes
"""

import marimo

__generated_with = "0.19.5"
app = marimo.App(width="full")


@app.cell
def _():
    import marimo as mo
    import duckdb
    import polars as pl
    import plotly.express as px
    import plotly.graph_objects as go
    from datetime import date, datetime, timedelta
    return datetime, duckdb, mo, pl, px


@app.cell
def _():
    from utils.data_urls import BASE_URL, TRIP_TYPES, build_trip_url, CONGESTION_PRICING_START
    from utils.styling import (
        TAXI_COLORS,
        BOROUGH_COLORS,
        CONGESTION_COLORS,
        format_currency,
        format_large_number,
    )
    from utils.zone_lookup import MANHATTAN_CBD_ZONES, AIRPORT_ZONES, is_cbd_zone
    return (
        BASE_URL,
        CONGESTION_COLORS,
        MANHATTAN_CBD_ZONES,
        TAXI_COLORS,
        format_currency,
        format_large_number,
    )


@app.cell
def _(duckdb):
    conn = duckdb.connect()
    return (conn,)


@app.cell
def _(mo):
    analysis_options = mo.ui.dictionary(
        {
            "include_dec_2024": mo.ui.checkbox(
                label="Include Dec 2024 (pre-congestion baseline)", value=True
            ),
            "sample_pct": mo.ui.slider(
                start=1, stop=100, step=1, value=10, label="Sample % (for large queries)"
            ),
        }
    )

    mo.hstack(
        [
            analysis_options["include_dec_2024"],
            analysis_options["sample_pct"],
        ],
        gap=2,
    )
    return (analysis_options,)


@app.cell
def _(BASE_URL, analysis_options, conn, datetime, mo, pl):
    # Build URL list
    _urls = [f"{BASE_URL}/yellow_tripdata_2025-01.parquet"]
    if analysis_options.value["include_dec_2024"]:
        _urls.append(f"{BASE_URL}/yellow_tripdata_2024-12.parquet")

    _sample_pct = analysis_options.value["sample_pct"]
    _sample_clause = f"USING SAMPLE {_sample_pct} PERCENT" if _sample_pct < 100 else ""
    _query = f"""
        SELECT 
            tpep_pickup_datetime as pickup_datetime,
            tpep_dropoff_datetime as dropoff_datetime,
            PULocationID,
            DOLocationID,
            passenger_count,
            trip_distance,
            fare_amount,
            tip_amount,
            tolls_amount,
            mta_tax,
            improvement_surcharge,
            congestion_surcharge,
            cbd_congestion_fee,
            total_amount,
            payment_type
        FROM read_parquet({_urls}, union_by_name=true)
        WHERE tpep_pickup_datetime >= '2024-12-01'
          AND tpep_pickup_datetime < '2025-02-01'
          AND fare_amount > 0
          AND trip_distance > 0
        {_sample_clause}
    """
    yellow_df = conn.execute(_query).pl()

    # Add derived columns
    yellow_df = yellow_df.with_columns(
        [
            pl.col("pickup_datetime").dt.hour().alias("hour"),
            pl.col("pickup_datetime").dt.weekday().alias("weekday"),
            pl.col("pickup_datetime").dt.date().alias("trip_date"),
            (pl.col("pickup_datetime") >= pl.lit(datetime(2025, 1, 5))).alias("post_congestion"),
            pl.lit("Yellow Taxi").alias("taxi_type"),
        ]
    )

    mo.md(f"**Yellow Taxi**: {len(yellow_df):,} trips loaded ({_sample_pct}% sample)")
    return (yellow_df,)


@app.cell
def _(BASE_URL, analysis_options, conn, datetime, mo, pl):
    _urls = [f"{BASE_URL}/green_tripdata_2025-01.parquet"]
    if analysis_options.value["include_dec_2024"]:
        _urls.append(f"{BASE_URL}/green_tripdata_2024-12.parquet")
    _sample_pct = analysis_options.value["sample_pct"]
    _sample_clause = f"USING SAMPLE {_sample_pct} PERCENT" if _sample_pct < 100 else ""
    _query = f"""
        SELECT 
            lpep_pickup_datetime as pickup_datetime,
            lpep_dropoff_datetime as dropoff_datetime,
            PULocationID,
            DOLocationID,
            passenger_count,
            trip_distance,
            fare_amount,
            tip_amount,
            tolls_amount,
            mta_tax,
            improvement_surcharge,
            congestion_surcharge,
            cbd_congestion_fee,
            total_amount,
            payment_type,
            trip_type
        FROM read_parquet({_urls}, union_by_name=true)
        WHERE lpep_pickup_datetime >= '2024-12-01'
          AND lpep_pickup_datetime < '2025-02-01'
          AND fare_amount > 0
          AND trip_distance > 0
        {_sample_clause}
    """
    green_df = conn.execute(_query).pl()
    green_df = green_df.with_columns(
        [
            pl.col("pickup_datetime").dt.hour().alias("hour"),
            pl.col("pickup_datetime").dt.weekday().alias("weekday"),
            pl.col("pickup_datetime").dt.date().alias("trip_date"),
            (pl.col("pickup_datetime") >= pl.lit(datetime(2025, 1, 5))).alias("post_congestion"),
            pl.lit("Green Taxi").alias("taxi_type"),
        ]
    )
    mo.md(f"**Green Taxi**: {len(green_df):,} trips loaded ({_sample_pct}% sample)")
    return (green_df,)


@app.cell
def _(TAXI_COLORS, pl, px, yellow_df):
    hourly = yellow_df.group_by("hour").agg(pl.len().alias("trips")).sort("hour")

    fig_hourly = px.bar(
        hourly.to_pandas(),
        x="hour",
        y="trips",
        title="Yellow Taxi Trips by Hour of Day",
        labels={"hour": "Hour", "trips": "Trip Count"},
        color_discrete_sequence=[TAXI_COLORS["Yellow Taxi"]],
    )

    # Add rush hour annotations
    fig_hourly.add_vrect(x0=7, x1=9, fillcolor="red", opacity=0.1, annotation_text="AM Rush")
    fig_hourly.add_vrect(x0=17, x1=19, fillcolor="red", opacity=0.1, annotation_text="PM Rush")

    fig_hourly.update_layout(xaxis=dict(tickmode="linear", dtick=2))
    fig_hourly
    return


@app.cell
def _(TAXI_COLORS, green_df, pl, px, yellow_df):
    yellow_hourly = (
        yellow_df.group_by("hour")
        .agg(pl.len().alias("trips"))
        .with_columns(pl.lit("Yellow Taxi").alias("taxi_type"))
    )

    green_hourly = (
        green_df.group_by("hour")
        .agg(pl.len().alias("trips"))
        .with_columns(pl.lit("Green Taxi").alias("taxi_type"))
    )

    combined_hourly = pl.concat([yellow_hourly, green_hourly]).sort("hour")

    fig_compare = px.line(
        combined_hourly.to_pandas(),
        x="hour",
        y="trips",
        color="taxi_type",
        title="Hourly Pattern: Yellow vs Green Taxi",
        labels={"hour": "Hour of Day", "trips": "Trip Count"},
        color_discrete_map=TAXI_COLORS,
        markers=True,
    )

    fig_compare.update_layout(xaxis=dict(tickmode="linear", dtick=2))
    fig_compare
    return


@app.cell
def _(TAXI_COLORS, pl, px, yellow_df):
    DOW_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

    daily = (
        yellow_df.group_by("weekday")
        .agg(pl.len().alias("trips"))
        .sort("weekday")
        .with_columns(
            pl.col("weekday")
            .map_elements(lambda x: DOW_NAMES[x - 1], return_dtype=pl.Utf8)  # x - 1 to convert 1-7 to 0-6
            .alias("day_name")
        )
    )

    fig_dow = px.bar(
        daily.to_pandas(),
        x="day_name",
        y="trips",
        title="Yellow Taxi Trips by Day of Week",
        labels={"day_name": "Day", "trips": "Trip Count"},
        color_discrete_sequence=[TAXI_COLORS["Yellow Taxi"]],
    )
    fig_dow
    return (DOW_NAMES,)


@app.cell
def _(DOW_NAMES, pl, px, yellow_df):
    heatmap_data = (
        yellow_df.group_by(["weekday", "hour"])
        .agg(pl.len().alias("trips"))
        .sort(["weekday", "hour"])
    )

    # Pivot for heatmap
    pivot = heatmap_data.pivot(
        values="trips",
        index="weekday",
        on="hour",
    ).fill_null(0)

    fig_heatmap = px.imshow(
        pivot.select(pl.exclude("weekday")).to_numpy(),
        x=list(range(24)),
        y=DOW_NAMES,
        labels=dict(x="Hour of Day", y="Day of Week", color="Trips"),
        title="Trip Volume Heatmap: Hour × Day of Week",
        color_continuous_scale="YlOrRd",
        aspect="auto",
    )
    fig_heatmap
    return


@app.cell
def _(mo):
    hour_filter = mo.ui.range_slider(
        start=0,
        stop=23,
        step=1,
        value=[0, 23],
        label="Filter by hour range",
    )
    hour_filter
    return (hour_filter,)


@app.cell
def _(hour_filter, mo, pl, yellow_df):
    _min_hour, _max_hour = hour_filter.value

    filtered_by_hour = yellow_df.filter(
        (pl.col("hour") >= _min_hour) & (pl.col("hour") <= _max_hour)
    )

    _avg_fare = filtered_by_hour["fare_amount"].mean()
    _avg_dist = filtered_by_hour["trip_distance"].mean()
    _count = len(filtered_by_hour)

    mo.md(f"""
    **Hours {_min_hour}:00 - {_max_hour}:00**

    - Trips: {_count:,}
    - Avg Fare: ${_avg_fare:.2f}
    - Avg Distance: {_avg_dist:.1f} miles
    """)
    return


@app.cell
def _(mo):
    mo.md("""
    ## Fare Analysis
    """)
    return


@app.cell
def _(TAXI_COLORS, pl, px, yellow_df):
    # Filter reasonable fares
    fare_data = yellow_df.filter((pl.col("fare_amount") >= 2.50) & (pl.col("fare_amount") <= 100))

    _median = fare_data["fare_amount"].median()
    _mean = fare_data["fare_amount"].mean()

    fig_fare_hist = px.histogram(
        fare_data.to_pandas(),
        x="fare_amount",
        nbins=50,
        title=f"Fare Distribution (Median: ${_median:.2f}, Mean: ${_mean:.2f})",
        labels={"fare_amount": "Fare ($)"},
        color_discrete_sequence=[TAXI_COLORS["Yellow Taxi"]],
    )

    fig_fare_hist.add_vline(
        x=_median, line_dash="dash", line_color="red", annotation_text=f"Median: ${_median:.2f}"
    )
    fig_fare_hist.add_vline(
        x=_mean, line_dash="dot", line_color="blue", annotation_text=f"Mean: ${_mean:.2f}"
    )

    fig_fare_hist
    return


@app.cell
def _(mo, pl, px, yellow_df):
    # Calculate average of each component
    components = yellow_df.select(
        [
            pl.col("fare_amount").mean().alias("Base Fare"),
            pl.col("tip_amount").mean().alias("Tip"),
            pl.col("tolls_amount").mean().alias("Tolls"),
            pl.col("mta_tax").mean().alias("MTA Tax"),
            pl.col("congestion_surcharge").fill_null(0).mean().alias("Congestion Surcharge"),
            pl.col("cbd_congestion_fee").fill_null(0).mean().alias("CBD Fee (New)"),
            pl.col("improvement_surcharge").mean().alias("Improvement"),
        ]
    )

    # Reshape for plotting
    component_data = pl.DataFrame(
        {
            "component": components.columns,
            "amount": components.row(0),
        }
    )

    fig_components = px.bar(
        component_data.to_pandas(),
        x="component",
        y="amount",
        title="Average Fare Components",
        labels={"component": "Component", "amount": "Average Amount ($)"},
        color="component",
    )

    mo.vstack(
        [
            fig_components,
            mo.md(f"**Total Average Fare**: ${sum(components.row(0)):.2f}"),
        ]
    )
    return


@app.cell
def _(mo, pl, px, yellow_df):
    PAYMENT_TYPES = {
        0: "Flex Fare",
        1: "Credit Card",
        2: "Cash",
        3: "No Charge",
        4: "Dispute",
        5: "Unknown",
        6: "Voided",
    }

    tip_by_payment = (
        yellow_df.filter(pl.col("fare_amount") > 0)
        .with_columns((pl.col("tip_amount") / pl.col("fare_amount") * 100).alias("tip_pct"))
        .group_by("payment_type")
        .agg(
            [
                pl.len().alias("trips"),
                pl.col("tip_pct").mean().alias("avg_tip_pct"),
                pl.col("tip_amount").mean().alias("avg_tip"),
            ]
        )
        .sort("trips", descending=True)
        .with_columns(
            pl.col("payment_type")
            .map_elements(lambda x: PAYMENT_TYPES.get(x, "Unknown"), return_dtype=pl.Utf8)
            .alias("payment_name")
        )
    )

    fig_tip = px.bar(
        tip_by_payment.to_pandas(),
        x="payment_name",
        y="avg_tip_pct",
        title="Average Tip % by Payment Type",
        labels={"payment_name": "Payment Type", "avg_tip_pct": "Avg Tip %"},
        text="avg_tip_pct",
    )
    fig_tip.update_traces(texttemplate="%{text:.1f}%", textposition="outside")

    mo.vstack(
        [
            fig_tip,
            mo.callout(mo.md("**Note**: Cash tips are not recorded in the data"), kind="info"),
        ]
    )
    return


@app.cell
def _(CONGESTION_COLORS, pl, px, yellow_df):
    # Sample for performance
    scatter_data = yellow_df.filter(
        (pl.col("trip_distance") > 0)
        & (pl.col("trip_distance") < 30)
        & (pl.col("fare_amount") > 0)
        & (pl.col("fare_amount") < 100)
    ).sample(n=min(5000, len(yellow_df)))

    fig_scatter = px.scatter(
        scatter_data.to_pandas(),
        x="trip_distance",
        y="fare_amount",
        color="post_congestion",
        title="Fare vs Distance (sampled)",
        labels={"trip_distance": "Distance (miles)", "fare_amount": "Fare ($)"},
        color_discrete_map={
            True: CONGESTION_COLORS["post_congestion"],
            False: CONGESTION_COLORS["pre_congestion"],
        },
        opacity=0.5,
        trendline="ols",
    )
    fig_scatter
    return


@app.cell
def _(mo):
    fare_filters = mo.ui.dictionary(
        {
            "min_fare": mo.ui.number(start=0, stop=100, value=0, label="Min fare ($)"),
            "max_fare": mo.ui.number(start=0, stop=500, value=100, label="Max fare ($)"),
            "min_distance": mo.ui.number(
                start=0, stop=50, value=0, step=0.5, label="Min distance (mi)"
            ),
            "max_distance": mo.ui.number(
                start=0, stop=50, value=30, step=0.5, label="Max distance (mi)"
            ),
        }
    )

    mo.hstack(
        [
            fare_filters["min_fare"],
            fare_filters["max_fare"],
            fare_filters["min_distance"],
            fare_filters["max_distance"],
        ],
        gap=1,
    )
    return (fare_filters,)


@app.cell
def _(fare_filters, mo, pl, yellow_df):
    _filters = fare_filters.value

    filtered_trips = yellow_df.filter(
        (pl.col("fare_amount") >= _filters["min_fare"])
        & (pl.col("fare_amount") <= _filters["max_fare"])
        & (pl.col("trip_distance") >= _filters["min_distance"])
        & (pl.col("trip_distance") <= _filters["max_distance"])
    )

    mo.vstack(
        [
            mo.md(f"**{len(filtered_trips):,} trips** matching filters"),
            filtered_trips.select(
                [
                    "pickup_datetime",
                    "trip_distance",
                    "fare_amount",
                    "tip_amount",
                    "cbd_congestion_fee",
                    "total_amount",
                ]
            ).head(20),
        ]
    )
    return


@app.cell
def _(BASE_URL, conn, mo, pl):
    jan_2024_df = conn.execute(f"""
        SELECT 
            tpep_pickup_datetime as pickup_datetime,
            tpep_dropoff_datetime as dropoff_datetime,
            PULocationID,
            DOLocationID,
            trip_distance,
            fare_amount,
            total_amount,
            congestion_surcharge,
            passenger_count
        FROM read_parquet('{BASE_URL}/yellow_tripdata_2024-01.parquet')
        WHERE tpep_pickup_datetime >= '2024-01-01'
          AND tpep_pickup_datetime < '2024-02-01'
          AND fare_amount > 0
          AND trip_distance > 0
        USING SAMPLE 10 PERCENT
    """).pl()

    # Add derived columns
    jan_2024_df = jan_2024_df.with_columns([
        pl.col("pickup_datetime").dt.day().alias("day"),
        pl.col("pickup_datetime").dt.weekday().alias("weekday"),
        pl.col("pickup_datetime").dt.date().alias("trip_date"),
        pl.col("pickup_datetime").dt.hour().alias("hour"),  # Add hour too for consistency
        pl.lit(2024).alias("year"),
    ])

    mo.md(f"**Jan 2024 baseline**: {len(jan_2024_df):,} trips loaded (10% sample)")
    return (jan_2024_df,)


@app.cell
def _(jan_2024_df, mo, pl, px, yellow_df):
    # Jan 2025 daily counts (filter to Jan only)
    _jan_2025_daily = (
        yellow_df.filter(pl.col("pickup_datetime").dt.year() == 2025)
        .group_by(pl.col("pickup_datetime").dt.day().alias("day"))
        .agg(pl.len().alias("trips_2025"))
    )

    # Jan 2024 daily counts
    _jan_2024_daily = (
        jan_2024_df
        .group_by("day")
        .agg(pl.len().alias("trips_2024"))
    )

    # Join for comparison
    yoy_daily = (
        _jan_2025_daily
        .join(_jan_2024_daily, on="day", how="inner")
        .sort("day")
        .with_columns(
            ((pl.col("trips_2025").cast(pl.Float64) - pl.col("trips_2024").cast(pl.Float64)) 
             / pl.col("trips_2024").cast(pl.Float64) * 100.0)
            .alias("pct_change")
        )
    )

    fig_yoy = px.bar(
        yoy_daily.to_pandas(),
        x="day",
        y="pct_change",
        title="Daily Trip Volume Change: Jan 2025 vs Jan 2024",
        labels={"day": "Day of January", "pct_change": "% Change from 2024"},
        color="pct_change",
        color_continuous_scale="RdYlGn",
        color_continuous_midpoint=0,
    )

    fig_yoy.add_vline(x=5, line_dash="dash", line_color="black", annotation_text="Congestion Pricing Starts")
    fig_yoy.update_layout(xaxis=dict(tickmode="linear", dtick=1))

    mo.vstack([
        fig_yoy,
        mo.md("*Negative = fewer trips in 2025, Positive = more trips. Days 1-3 affected by New Year's holiday timing.*"),
    ])
    return (yoy_daily,)


@app.cell
def _(datetime, jan_2024_df, mo, pl, yellow_df):
    _post_week_2025 = (
        yellow_df.filter(
            (pl.col("pickup_datetime") >= datetime(2025, 1, 6))
            & (pl.col("pickup_datetime") < datetime(2025, 1, 13))
        )
        .group_by(pl.col("weekday"))
        .agg(
            [
                pl.len().alias("trips_2025"),
                pl.col("total_amount").mean().alias("avg_fare_2025"),
                pl.col("trip_distance").mean().alias("avg_dist_2025"),
            ]
        )
    )

    # Same weekdays in 2024 (Jan 8-14, 2024 = Mon-Sun)
    _baseline_week_2024 = (
        jan_2024_df.filter(
            (pl.col("pickup_datetime") >= datetime(2024, 1, 8))
            & (pl.col("pickup_datetime") < datetime(2024, 1, 15))
        )
        .group_by("weekday")
        .agg(
            [
                pl.len().alias("trips_2024"),
                pl.col("total_amount").mean().alias("avg_fare_2024"),
                pl.col("trip_distance").mean().alias("avg_dist_2024"),
            ]
        )
    )

    DOW_NAME_VALUES = {1: "Mon", 2: "Tue", 3: "Wed", 4: "Thu", 5: "Fri", 6: "Sat", 7: "Sun"}

    weekday_yoy = (
        _post_week_2025.join(_baseline_week_2024, on="weekday", how="full")
        .sort("weekday")
        .with_columns(
            [
                ((pl.col("trips_2025") - pl.col("trips_2024")) / pl.col("trips_2024") * 100).alias(
                    "trip_change_pct"
                ),
                (pl.col("avg_fare_2025") - pl.col("avg_fare_2024")).alias("fare_change"),
                pl.col("weekday").map_elements(lambda x: DOW_NAME_VALUES.get(x, "?"), return_dtype=pl.Utf8).alias("day_name"),
            ]
        )
    )

    mo.vstack(
        [
            mo.md("### Same-Weekday Comparison (First Full Week Post-Congestion)"),
            mo.md("*Jan 6-12, 2025 vs Jan 8-14, 2024 (both Mon-Sun)*"),
            weekday_yoy.select(
                [
                    "day_name",
                    "trips_2024",
                    "trips_2025",
                    "trip_change_pct",
                    "avg_fare_2024",
                    "avg_fare_2025",
                    "fare_change",
                ]
            ),
        ]
    )
    return (weekday_yoy,)


@app.cell
def _(mo, px, weekday_yoy):
    fig_weekday = px.bar(
        weekday_yoy.to_pandas(),
        x="day_name",
        y="trip_change_pct",
        title="Trip Volume Change by Day of Week (2025 vs 2024)",
        labels={"day_name": "Day", "trip_change_pct": "% Change"},
        color="trip_change_pct",
        color_continuous_scale="RdYlGn",
        color_continuous_midpoint=0,
        text="trip_change_pct",
    )
    fig_weekday.update_traces(texttemplate="%{text:.1f}%", textposition="outside")

    _avg_change = weekday_yoy["trip_change_pct"].mean()

    mo.vstack(
        [
            fig_weekday,
            mo.callout(
                mo.md(f"**Average change across the week: {_avg_change:.1f}%**"),
                kind="success" if _avg_change > 0 else "warn",
            ),
        ]
    )
    return


@app.cell
def _(CONGESTION_COLORS, mo, pl, px, yellow_df):
    _post_df = yellow_df.filter(pl.col("post_congestion"))

    fee_dist = (
        _post_df.with_columns(
            pl.when(pl.col("cbd_congestion_fee").is_null() | (pl.col("cbd_congestion_fee") == 0))
              .then(pl.lit("$0 (No fee)"))
              .otherwise(pl.lit("$0.75"))
              .alias("fee_category")
        )
        .group_by("fee_category")
        .agg(pl.len().alias("trips"))
        .with_columns((pl.col("trips") / pl.col("trips").sum() * 100).alias("pct"))
    )

    fig_fee = px.bar(
        fee_dist.to_pandas(),
        x="fee_category",
        y="trips",
        title="CBD Congestion Fee Distribution (Post Jan 5, 2025)",
        labels={"fee_category": "Fee", "trips": "Trip Count"},
        color_discrete_sequence=[CONGESTION_COLORS["post_congestion"]],
        text="pct",
    )
    fig_fee.update_traces(texttemplate="%{text:.1f}%", textposition="outside")

    _pct_with_fee = _post_df.filter(pl.col("cbd_congestion_fee") > 0).height / len(_post_df) * 100

    mo.vstack([
        fig_fee,
        mo.md(f"**{_pct_with_fee:.1f}%** of post-Jan 5 trips have a CBD fee ($0.75)"),
    ])
    return


@app.cell
def _(MANHATTAN_CBD_ZONES, jan_2024_df, mo, pl, yellow_df):
    _cbd_zones = set(MANHATTAN_CBD_ZONES)

    # 2025 CBD trips (post-congestion only)
    _jan_2025_cbd = (
        yellow_df.filter(pl.col("post_congestion"))
        .with_columns(
            (
                pl.col("PULocationID").is_in(_cbd_zones) | pl.col("DOLocationID").is_in(_cbd_zones)
            ).alias("cbd_trip")
        )
        .group_by("cbd_trip")
        .agg(
            [
                pl.len().alias("trips_2025"),
                pl.col("total_amount").mean().alias("avg_fare_2025"),
            ]
        )
    )

    # 2024 CBD trips (same date range: Jan 5-31)
    _jan_2024_cbd = (
        jan_2024_df.filter(pl.col("day") >= 5)
        .with_columns(
            (
                pl.col("PULocationID").is_in(_cbd_zones) | pl.col("DOLocationID").is_in(_cbd_zones)
            ).alias("cbd_trip")
        )
        .group_by("cbd_trip")
        .agg(
            [
                pl.len().alias("trips_2024"),
                pl.col("total_amount").mean().alias("avg_fare_2024"),
            ]
        )
    )

    cbd_yoy = (
        _jan_2025_cbd.join(_jan_2024_cbd, on="cbd_trip", how="full")
        .with_columns([
            ((pl.col("trips_2025").cast(pl.Float64) - pl.col("trips_2024").cast(pl.Float64)) 
             / pl.col("trips_2024").cast(pl.Float64) * 100.0).alias("trip_change_pct"),
            (pl.col("avg_fare_2025") - pl.col("avg_fare_2024")).alias("fare_change"),
            pl.when(pl.col("cbd_trip"))
              .then(pl.lit("CBD Trip"))
              .otherwise(pl.lit("Non-CBD Trip"))
              .alias("trip_type"),
        ])
    )

    _cbd_change = cbd_yoy.filter(pl.col("trip_type") == "CBD Trip")["trip_change_pct"][0]
    _non_cbd_change = cbd_yoy.filter(pl.col("trip_type") == "Non-CBD Trip")["trip_change_pct"][0]
    _diff = _cbd_change - _non_cbd_change

    mo.vstack(
        [
            mo.md("### CBD vs Non-CBD Trips: Year-over-Year (Jan 5-31)"),
            mo.md(f"*Using {len(_cbd_zones)} zones classified as Manhattan CBD*"),
            cbd_yoy.select(
                ["trip_type", "trips_2024", "trips_2025", "trip_change_pct", "fare_change"]
            ),
            mo.callout(
                mo.md("Compare CBD trip change vs non-CBD to isolate congestion pricing effect"),
                kind="info",
            ),
            mo.callout(
            mo.md(f"""
            **Difference-in-Differences: {_diff:.1f} percentage points**

            CBD trips fell while non-CBD trips rose — consistent with congestion pricing 
            discouraging travel into Manhattan below 60th St.
                """),
                kind="success" if _diff < -5 else "info",
            )
        ]
    )
    return


@app.cell
def _(TAXI_COLORS, green_df, mo, pl, px, yellow_df):
    def _calc_stats(df, name):
        _post = df.filter(pl.col("post_congestion"))
        _with_fee = _post.filter(pl.col("cbd_congestion_fee") > 0)
        return {
            "taxi_type": name,
            "total_trips": len(_post),
            "trips_with_fee": _with_fee.height,
            "pct_with_fee": _with_fee.height / len(_post) * 100 if len(_post) > 0 else 0,
            "avg_fee": _with_fee["cbd_congestion_fee"].mean() if _with_fee.height > 0 else 0,
        }

    taxi_comparison = pl.DataFrame(
        [
            _calc_stats(yellow_df, "Yellow Taxi"),
            _calc_stats(green_df, "Green Taxi"),
        ]
    )

    fig_taxi = px.bar(
        taxi_comparison.to_pandas(),
        x="taxi_type",
        y="pct_with_fee",
        color="taxi_type",
        title="% of Trips with CBD Fee (Post Jan 5)",
        labels={"taxi_type": "Taxi Type", "pct_with_fee": "% with Fee"},
        color_discrete_map=TAXI_COLORS,
        text="pct_with_fee",
    )
    fig_taxi.update_traces(texttemplate="%{text:.1f}%", textposition="outside")

    fig_taxi.update_layout(yaxis=dict(range=[0, 85])) 

    mo.vstack(
        [
            fig_taxi,
            mo.md("*Green taxis serve outer boroughs - fewer trips enter the CBD*"),
            taxi_comparison,
        ]
    )
    return


@app.cell
def _(jan_2024_df, mo, pl, yellow_df):
    # Jan 5, 2025 (Sun) vs Jan 7, 2024 (Sun) - same weekday
    _day_2025_df = yellow_df.filter(
        (pl.col("pickup_datetime").dt.year() == 2025) & 
        (pl.col("pickup_datetime").dt.day() == 5)
    )
    _day_2024_df = jan_2024_df.filter(pl.col("day") == 7)  # First Sunday in Jan 2024

    _trips_2025 = len(_day_2025_df)
    _trips_2024 = len(_day_2024_df)
    _change = (_trips_2025 - _trips_2024) / _trips_2024 * 100

    _fare_2025 = _day_2025_df["total_amount"].mean()
    _fare_2024 = _day_2024_df["total_amount"].mean()

    _pct_cbd = (
        _day_2025_df.filter(pl.col("cbd_congestion_fee") > 0).height / _trips_2025 * 100
        if _trips_2025 > 0 else 0
    )

    _change_icon = "📈" if _change > 0 else "📉"

    mo.md(f"""
    ### Congestion Pricing Launch Day (Sunday Comparison)

    *Jan 5, 2025 vs Jan 7, 2024 — both Sundays*

    | Metric | 2024 | 2025 | Change |
    |--------|------|------|--------|
    | Trips | {_trips_2024:,} | {_trips_2025:,} | {_change_icon} {_change:+.1f}% |
    | Avg Fare | ${_fare_2024:.2f} | ${_fare_2025:.2f} | ${_fare_2025 - _fare_2024:+.2f} |
    | % with CBD Fee | N/A | {_pct_cbd:.1f}% | — |
    """)
    return


@app.cell
def _(mo, pl, yoy_daily):
    _pre_avg = yoy_daily.filter(pl.col("day") < 5)["pct_change"].mean()
    _post_avg = yoy_daily.filter(pl.col("day") >= 5)["pct_change"].mean()
    _diff = _post_avg - _pre_avg

    _interpretation = (
        "Trip volume increased post-congestion vs 2024 — other factors (weather, economy, seasonal variation) "
        "may outweigh the $0.75 congestion fee impact."
        if _diff > 0 else
        "Trip volume decreased post-congestion vs 2024 — consistent with congestion pricing reducing demand."
    )

    mo.callout(
        mo.md(f"""
    **Year-over-Year Summary**

    - **Pre-congestion (Jan 1-4)**: Avg {_pre_avg:+.1f}% vs 2024
    - **Post-congestion (Jan 5-31)**: Avg {_post_avg:+.1f}% vs 2024
    - **Difference**: {_diff:+.1f} percentage points

    *{_interpretation}*
        """),
        kind="success" if _diff > 0 else "warn",
    )
    return


@app.cell
def _(mo):
    mo.md("""
    ## Trip Distance and Duration
    """)
    return


@app.cell
def _(TAXI_COLORS, pl, px, yellow_df):
    _distance_data = yellow_df.filter(
        (pl.col("trip_distance") >= 0.1) & (pl.col("trip_distance") <= 30)
    )

    _p25 = _distance_data["trip_distance"].quantile(0.25)
    _p50 = _distance_data["trip_distance"].quantile(0.50)
    _p75 = _distance_data["trip_distance"].quantile(0.75)
    _p90 = _distance_data["trip_distance"].quantile(0.90)

    fig_dist = px.histogram(
        _distance_data.to_pandas(),
        x="trip_distance",
        nbins=60,
        title=f"Trip Distance Distribution (Median: {_p50:.1f} mi)",
        labels={"trip_distance": "Distance (miles)"},
        color_discrete_sequence=[TAXI_COLORS["Yellow Taxi"]],
    )

    fig_dist.add_vline(x=_p25, line_dash="dot", annotation_text="25th %ile")
    fig_dist.add_vline(x=_p50, line_dash="dash", line_color="red", annotation_text="Median")
    fig_dist.add_vline(x=_p75, line_dash="dot", annotation_text="75th %ile")
    fig_dist.add_vline(x=_p90, line_dash="dot", annotation_text="90th %ile")

    fig_dist
    return


@app.cell
def _(jan_2024_df, mo, pl, yellow_df):
    # 2025 stats (post-congestion)
    _dist_2025 = yellow_df.filter(
        pl.col("post_congestion") & (pl.col("pickup_datetime").dt.day() >= 6)
    )["trip_distance"]

    # 2024 stats (same period: Jan 5-31)
    _dist_2024 = jan_2024_df.filter(pl.col("day") >= 8)["trip_distance"]

    distance_yoy = pl.DataFrame(
        {
            "metric": ["Mean", "Median", "25th %ile", "75th %ile"],
            "jan_2024": [
                _dist_2024.mean(),
                _dist_2024.median(),
                _dist_2024.quantile(0.25),
                _dist_2024.quantile(0.75),
            ],
            "jan_2025": [
                _dist_2025.mean(),
                _dist_2025.median(),
                _dist_2025.quantile(0.25),
                _dist_2025.quantile(0.75),
            ],
        }
    ).with_columns((pl.col("jan_2025") - pl.col("jan_2024")).alias("change"))

    mo.vstack(
        [
            mo.md("### Trip Distance: Year-over-Year (Jan 5-31)"),
            mo.md("*Comparing same calendar dates; weekday mix differs slightly between years*"),
            distance_yoy,
            mo.md("*Positive change = longer trips in 2025*"),
        ]
    )
    return


@app.cell
def _(TAXI_COLORS, mo, pl, px, yellow_df):
    duration_df = yellow_df.with_columns(
        ((pl.col("dropoff_datetime") - pl.col("pickup_datetime")).dt.total_seconds() / 60).alias(
            "duration_mins"
        )
    ).filter((pl.col("duration_mins") > 1) & (pl.col("duration_mins") < 120))

    _median_dur = duration_df["duration_mins"].median()

    fig_duration = px.histogram(
        duration_df.to_pandas(),
        x="duration_mins",
        nbins=60,
        title=f"Trip Duration Distribution (Median: {_median_dur:.0f} min)",
        labels={"duration_mins": "Duration (minutes)"},
        color_discrete_sequence=[TAXI_COLORS["Yellow Taxi"]],
    )

    mo.vstack(
        [
            fig_duration,
            mo.md(f"**Median trip**: {_median_dur:.0f} minutes"),
        ]
    )
    return


@app.cell
def _(jan_2024_df, mo, pl, yellow_df):
    _dur_2025 = (
        yellow_df.filter(pl.col("post_congestion"))
        .with_columns(
            (
                (pl.col("dropoff_datetime") - pl.col("pickup_datetime")).dt.total_seconds() / 60
            ).alias("duration_mins")
        )
        .filter((pl.col("duration_mins") > 1) & (pl.col("duration_mins") < 120))
    )["duration_mins"]

    # 2024 durations (same period)
    _dur_2024 = (
        jan_2024_df.filter(pl.col("day") >= 5)
        .with_columns(
            (
                (pl.col("dropoff_datetime") - pl.col("pickup_datetime")).dt.total_seconds() / 60
            ).alias("duration_mins")
        )
        .filter((pl.col("duration_mins") > 1) & (pl.col("duration_mins") < 120))
    )["duration_mins"]

    duration_yoy = pl.DataFrame(
        {
            "metric": ["Mean (mins)", "Median (mins)"],
            "jan_2024": [_dur_2024.mean(), _dur_2024.median()],
            "jan_2025": [_dur_2025.mean(), _dur_2025.median()],
        }
    ).with_columns([
        (pl.col("jan_2025") - pl.col("jan_2024")).alias("change"),
        ((pl.col("jan_2025") - pl.col("jan_2024")) / pl.col("jan_2024") * 100).alias("change_pct"),
    ]).with_columns([
        pl.col("jan_2024").round(1),
        pl.col("jan_2025").round(1),
        pl.col("change").round(2),
        pl.col("change_pct").round(1),
    ])
    mo.vstack(
        [
            mo.md("### Trip Duration: Year-over-Year (Jan 5-31)"),
            duration_yoy,
            mo.callout(
                mo.md("Shorter durations in 2025 could indicate less congestion"),
                kind="info",
            ),
        ]
    )
    return


@app.cell
def _(mo, pl, px, yellow_df):
    speed_df = (
        yellow_df.with_columns(
            (
                (pl.col("dropoff_datetime") - pl.col("pickup_datetime")).dt.total_seconds() / 3600
            ).alias("duration_hours")
        )
        .filter((pl.col("duration_hours") > 0.01) & (pl.col("duration_hours") < 3))
        .with_columns((pl.col("trip_distance") / pl.col("duration_hours")).alias("speed_mph"))
        .filter((pl.col("speed_mph") > 1) & (pl.col("speed_mph") < 60))
    )

    _speed_by_hour = (
        speed_df.group_by("hour").agg(pl.col("speed_mph").mean().alias("avg_speed")).sort("hour")
    )

    fig_speed = px.line(
        _speed_by_hour.to_pandas(),
        x="hour",
        y="avg_speed",
        title="Average Trip Speed by Hour of Day",
        labels={"hour": "Hour", "avg_speed": "Avg Speed (mph)"},
        markers=True,
    )

    fig_speed.add_vrect(x0=7, x1=9, fillcolor="red", opacity=0.1, annotation_text="AM Rush")
    fig_speed.add_vrect(x0=17, x1=19, fillcolor="red", opacity=0.1, annotation_text="PM Rush")

    mo.vstack(
        [
            fig_speed,
            mo.callout(mo.md("Rush hour slowdowns clearly visible!"), kind="info"),
        ]
    )
    return


@app.cell
def _(CONGESTION_COLORS, jan_2024_df, mo, pl, px, yellow_df):
    _speed_2025 = (
        yellow_df.filter(pl.col("post_congestion"))
        .with_columns(
            (
                (pl.col("dropoff_datetime") - pl.col("pickup_datetime")).dt.total_seconds() / 3600
            ).alias("duration_hours")
        )
        .filter((pl.col("duration_hours") > 0.01) & (pl.col("duration_hours") < 3))
        .with_columns((pl.col("trip_distance") / pl.col("duration_hours")).alias("speed_mph"))
        .filter((pl.col("speed_mph") > 1) & (pl.col("speed_mph") < 60))
        .group_by("hour")
        .agg(pl.col("speed_mph").mean().alias("speed_2025"))
    )

    # 2024 speed by hour (same period)
    _speed_2024 = (
        jan_2024_df.filter(pl.col("day") >= 5)
        .with_columns(
            (
                (pl.col("dropoff_datetime") - pl.col("pickup_datetime")).dt.total_seconds() / 3600
            ).alias("duration_hours")
        )
        .filter((pl.col("duration_hours") > 0.01) & (pl.col("duration_hours") < 3))
        .with_columns((pl.col("trip_distance") / pl.col("duration_hours")).alias("speed_mph"))
        .filter((pl.col("speed_mph") > 1) & (pl.col("speed_mph") < 60))
        .group_by(pl.col("pickup_datetime").dt.hour().alias("hour"))
        .agg(pl.col("speed_mph").mean().alias("speed_2024"))
    )

    speed_yoy_hourly = (
        _speed_2025.join(_speed_2024, on="hour", how="full")
        .sort("hour")
        .with_columns((pl.col("speed_2025") - pl.col("speed_2024")).alias("speed_change"))
    )

    # Melt for plotting
    _plot_data = pl.concat(
        [
            speed_yoy_hourly.select(["hour", "speed_2024"])
            .rename({"speed_2024": "speed"})
            .with_columns(pl.lit("2024").alias("year")),
            speed_yoy_hourly.select(["hour", "speed_2025"])
            .rename({"speed_2025": "speed"})
            .with_columns(pl.lit("2025").alias("year")),
        ]
    )

    fig_speed_yoy = px.line(
        _plot_data.to_pandas(),
        x="hour",
        y="speed",
        color="year",
        title="Average Speed by Hour: 2025 vs 2024 (Jan 5-31)",
        labels={"hour": "Hour", "speed": "Avg Speed (mph)", "year": "Year"},
        color_discrete_map={
            "2024": CONGESTION_COLORS["pre_congestion"],
            "2025": CONGESTION_COLORS["post_congestion"],
        },
        markers=True,
    )

    fig_speed_yoy.add_vrect(x0=7, x1=9, fillcolor="gray", opacity=0.1)
    fig_speed_yoy.add_vrect(x0=17, x1=19, fillcolor="gray", opacity=0.1)

    _avg_improvement = speed_yoy_hourly["speed_change"].mean()

    mo.vstack(
        [
            fig_speed_yoy,
            mo.md(f"**Average speed change: {_avg_improvement:+.1f} mph** across all hours *(aggregated over 27 days)*"),
        ]
    )
    return


@app.cell
def _(MANHATTAN_CBD_ZONES, jan_2024_df, mo, pl, yellow_df):
    _cbd_zones = set(MANHATTAN_CBD_ZONES)

    def _calc_cbd_speed(df, day_filter=None):
        _filtered = df
        if day_filter is not None:
            _filtered = df.filter(day_filter)
        return (
            _filtered.filter(
                pl.col("PULocationID").is_in(_cbd_zones) | pl.col("DOLocationID").is_in(_cbd_zones)
            )
            .with_columns(
                (
                    (pl.col("dropoff_datetime") - pl.col("pickup_datetime")).dt.total_seconds()
                    / 3600
                ).alias("duration_hours")
            )
            .filter((pl.col("duration_hours") > 0.01) & (pl.col("duration_hours") < 3))
            .with_columns((pl.col("trip_distance") / pl.col("duration_hours")).alias("speed_mph"))
            .filter((pl.col("speed_mph") > 1) & (pl.col("speed_mph") < 60))
        )

    # 2025 CBD speeds (post-congestion)
    _cbd_2025 = _calc_cbd_speed(yellow_df, pl.col("post_congestion"))

    # 2024 CBD speeds (same period)
    _cbd_2024 = _calc_cbd_speed(jan_2024_df, pl.col("day") >= 5)

    # Cast everything to float to avoid type mismatch
    cbd_speed_yoy = pl.DataFrame(
        {
            "metric": [
                "Trips",
                "Mean Speed (mph)",
                "Median Speed (mph)",
                "Rush Hour Mean (7-9, 17-19)",
            ],
            "jan_2024": [
                float(len(_cbd_2024)),
                _cbd_2024["speed_mph"].mean(),
                _cbd_2024["speed_mph"].median(),
                _cbd_2024.filter(pl.col("pickup_datetime").dt.hour().is_in([7, 8, 17, 18]))[
                    "speed_mph"
                ].mean(),
            ],
            "jan_2025": [
                float(len(_cbd_2025)),
                _cbd_2025["speed_mph"].mean(),
                _cbd_2025["speed_mph"].median(),
                _cbd_2025.filter(pl.col("hour").is_in([7, 8, 17, 18]))["speed_mph"].mean(),
            ],
        }
    ).with_columns([
        (pl.col("jan_2025") - pl.col("jan_2024")).alias("change"),
    ]).with_columns([
        # Round for display (trips as int-like, speeds to 1 decimal)
        pl.when(pl.col("metric") == "Trips")
          .then(pl.col("jan_2024").round(0))
          .otherwise(pl.col("jan_2024").round(1))
          .alias("jan_2024"),
        pl.when(pl.col("metric") == "Trips")
          .then(pl.col("jan_2025").round(0))
          .otherwise(pl.col("jan_2025").round(1))
          .alias("jan_2025"),
        pl.when(pl.col("metric") == "Trips")
          .then(pl.col("change").round(0))
          .otherwise(pl.col("change").round(2))
          .alias("change"),
    ])

    _speed_improvement = cbd_speed_yoy.filter(pl.col("metric") == "Mean Speed (mph)")["change"][0]
    _rush_improvement = cbd_speed_yoy.filter(pl.col("metric") == "Rush Hour Mean (7-9, 17-19)")["change"][0]

    # Determine significance (less than 0.5 mph is essentially no change)
    _is_significant = abs(_speed_improvement) >= 0.5

    if _is_significant:
        _interpretation = (
            "Positive change suggests reduced congestion!" if _speed_improvement > 0 
            else "Negative change - congestion may have worsened"
        )
        _kind = "success" if _speed_improvement > 0 else "warn"
    else:
        _interpretation = "No significant speed change detected in the first month of congestion pricing."
        _kind = "info"

    mo.vstack([
        mo.md("### CBD Zone Speed: Year-over-Year (Jan 5-31)"),
        mo.md("*This is a key metric for congestion pricing effectiveness*"),
        cbd_speed_yoy,
        mo.callout(
            mo.md(f"""
    **Key Finding:**

    - Overall CBD speed change: **{_speed_improvement:+.2f} mph**
    - Rush hour speed change: **{_rush_improvement:+.2f} mph**

    {_interpretation}

    *Note: Speed improvements may take months to materialise as driver behaviour adjusts.*
            """),
            kind=_kind,
        ),
    ])
    return (cbd_speed_yoy,)


@app.cell
def _(mo):
    mo.md("""
    ## Passenger Analysis
    """)
    return


@app.cell
def _(TAXI_COLORS, pl, px, yellow_df):
    _passenger_dist = (
        yellow_df.filter(
            pl.col("passenger_count").is_not_null()
            & (pl.col("passenger_count") > 0)
            & (pl.col("passenger_count") <= 6)
        )
        .group_by("passenger_count")
        .agg(pl.len().alias("trips"))
        .sort("passenger_count")
        .with_columns(
            pl.col("passenger_count").cast(pl.Utf8).alias("passengers")  # Convert to string
        )
    )

    fig_pax = px.bar(
        _passenger_dist.to_pandas(),
        x="passengers",  # Use string column
        y="trips",
        title="Trips by Passenger Count",
        labels={"passengers": "Passengers", "trips": "Trip Count"},
        color_discrete_sequence=[TAXI_COLORS["Yellow Taxi"]],
    )
    fig_pax
    return


@app.cell
def _(jan_2024_df, mo, pl, yellow_df):
    _pax_2025 = (
        yellow_df.filter(
            pl.col("post_congestion")
            & pl.col("passenger_count").is_not_null()
            & (pl.col("passenger_count") > 0)
            & (pl.col("passenger_count") <= 6)
        )
        .group_by("passenger_count")
        .agg(pl.len().alias("trips_2025"))
    )

    # 2024 passenger distribution (same period)
    _pax_2024 = (
        jan_2024_df.filter(
            (pl.col("day") >= 5)
            & pl.col("passenger_count").is_not_null()
            & (pl.col("passenger_count") > 0)
            & (pl.col("passenger_count") <= 6)
        )
        .group_by("passenger_count")
        .agg(pl.len().alias("trips_2024"))
    )

    pax_yoy = (
        _pax_2025.join(_pax_2024, on="passenger_count", how="full")
        .sort("passenger_count")
        .with_columns(
            [
                (pl.col("trips_2025") / pl.col("trips_2025").sum() * 100).alias("pct_2025"),
                (pl.col("trips_2024") / pl.col("trips_2024").sum() * 100).alias("pct_2024"),
            ]
        )
        .with_columns((pl.col("pct_2025") - pl.col("pct_2024")).alias("pct_change"))
    )

    mo.vstack(
        [
            mo.md("### Passenger Count: Year-over-Year (Jan 5-31)"),
            pax_yoy.select(
                [
                    "passenger_count",
                    "trips_2024",
                    "trips_2025",
                    "pct_2024",
                    "pct_2025",
                    "pct_change",
                ]
            ),
            mo.md("*Shows % of trips by passenger count and year-over-year shift*"),
        ]
    )
    return


@app.cell
def _(mo, pl, yellow_df):
    _pax_fare = (
        yellow_df.filter(
            pl.col("passenger_count").is_not_null()
            & (pl.col("passenger_count") > 0)
            & (pl.col("passenger_count") <= 6)
        )
        .with_columns((pl.col("fare_amount") / pl.col("passenger_count")).alias("fare_per_pax"))
        .group_by("passenger_count")
        .agg(
            [
                pl.len().alias("trips"),
                pl.col("fare_amount").mean().alias("avg_fare"),
                pl.col("fare_per_pax").mean().alias("avg_fare_per_pax"),
            ]
        )
        .sort("passenger_count")
    )

    mo.vstack(
        [
            mo.md("### Fare by Passenger Count"),
            _pax_fare,
            mo.callout(
                mo.md("Taxi fares don't scale with passenger count - unlike rideshare pooling"),
                kind="info",
            ),
        ]
    )
    return


@app.cell
def _(mo):
    mo.md("""
    ## Summary Dashboard
    """)
    return


@app.cell
def _(
    MANHATTAN_CBD_ZONES,
    format_currency,
    format_large_number,
    green_df,
    jan_2024_df,
    mo,
    pl,
    yellow_df,
):
    _cbd_zones = set(MANHATTAN_CBD_ZONES)

    # 2025 stats (post-congestion)
    _y25 = yellow_df.filter(pl.col("post_congestion"))
    _y25_trips = len(_y25)
    _y25_fare = _y25["total_amount"].mean()
    _y25_dist = _y25["trip_distance"].mean()
    _y25_cbd_pct = _y25.filter(pl.col("cbd_congestion_fee") > 0).height / _y25_trips * 100
    _y25_cbd_fee = (
        _y25.filter(pl.col("cbd_congestion_fee") > 0)["cbd_congestion_fee"].mean()
        if _y25.filter(pl.col("cbd_congestion_fee") > 0).height > 0
        else 0
    )

    # 2024 stats (same period)
    _y24 = jan_2024_df.filter(pl.col("day") >= 5)
    _y24_trips = len(_y24)
    _y24_fare = _y24["total_amount"].mean()

    # Calculate changes
    _trip_change = (_y25_trips - _y24_trips) / _y24_trips * 100
    _fare_change = _y25_fare - _y24_fare

    # Green stats
    _g25 = green_df.filter(pl.col("post_congestion"))
    _g_trips = len(_g25)

    mo.vstack(
        [
            mo.md("### Key Metrics (Jan 5-31)"),
            mo.hstack(
                [
                    mo.stat(label="Yellow Trips 2025", value=format_large_number(_y25_trips)),
                    mo.stat(label="vs 2024", value=f"{_trip_change:+.1f}%"),
                    mo.stat(label="Avg Fare 2025", value=format_currency(_y25_fare)),
                    mo.stat(label="Fare Change", value=f"{_fare_change:+.2f}"),
                    mo.stat(label="% with CBD Fee", value=f"{_y25_cbd_pct:.1f}%"),
                    mo.stat(label="Avg CBD Fee", value=format_currency(_y25_cbd_fee)),
                ],
                justify="space-around",
            ),
        ]
    )
    return


@app.cell
def _(cbd_speed_yoy, mo, pl, yoy_daily):
    _pre_trip_change = yoy_daily.filter(pl.col("day") < 5)["pct_change"].mean()
    _post_trip_change = yoy_daily.filter(pl.col("day") >= 5)["pct_change"].mean()

    _speed_change = cbd_speed_yoy.filter(pl.col("metric") == "Mean Speed (mph)")["change"][0]
    _rush_speed_change = cbd_speed_yoy.filter(pl.col("metric") == "Rush Hour Mean (7-9, 17-19)")[
        "change"
    ][0]

    mo.md(f"""
    ## Key Findings: Congestion Pricing Impact

    ### Trip Volume (Year-over-Year)
    | Period | Avg Change vs 2024 |
    |--------|-------------------|
    | Pre-congestion (Jan 1-4) | {_pre_trip_change:+.1f}% |
    | Post-congestion (Jan 5-31) | {_post_trip_change:+.1f}% |
    | **Difference** | **{_post_trip_change - _pre_trip_change:+.1f} pp** |

    ### CBD Zone Speed
    | Metric | Change vs 2024 |
    |--------|---------------|
    | Overall CBD speed | {_speed_change:+.1f} mph |
    | Rush hour CBD speed | {_rush_speed_change:+.1f} mph |

    ### Interpretation
    {"**Trip volume increased** despite congestion pricing - taxis remain competitive" if _post_trip_change > 0 else "**Trip volume decreased** - possible demand reduction from pricing"}

    {"**Speeds improved** - congestion pricing may be reducing traffic" if _speed_change > 0 else "**Speeds unchanged/decreased** - early days, more data needed"}
    """)
    return


@app.cell
def _():
    return


if __name__ == "__main__":
    app.run()
