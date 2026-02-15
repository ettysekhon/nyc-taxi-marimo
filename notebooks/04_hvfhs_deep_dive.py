"""
NYC Taxi Marimo - Notebook 04: High-Volume FHV Deep Dive

Deep analysis of Uber, Lyft, Via, and Juno trip data (HVFHS dataset).
This is the richest dataset with detailed pricing, shared rides, and driver pay.

Learning Objectives:
    1. Identify trips by company using hvfhs_license_num
    2. Analyze pricing structures (base fare, tips, driver pay)
    3. Explore shared/pooled ride patterns
    4. Compare company market share and behaviour
    5. Investigate congestion pricing impact by company

Company Identification:
    - HV0002: Juno (defunct since 2019, historical data only)
    - HV0003: Uber
    - HV0004: Via
    - HV0005: Lyft

Data Richness:
    Unlike basic FHV data, HVFHS includes:
    - Detailed pricing: base_passenger_fare, tolls, tips, driver_pay
    - Shared ride flags: shared_request_flag, shared_match_flag
    - Accessibility: wav_request_flag, wav_match_flag
    - Congestion fees: congestion_surcharge, cbd_congestion_fee, airport_fee

Time estimate: 90-120 minutes
"""

import marimo

__generated_with = "0.19.5"
app = marimo.App(width="full")


@app.cell
def _():
    from datetime import datetime

    import duckdb
    import marimo as mo
    import plotly.express as px
    import polars as pl
    return datetime, duckdb, mo, pl, px


@app.cell
def _():
    from utils.company_codes import (
        COMPANY_COLORS,
        HVFHS_COMPANIES,
    )
    from utils.styling import (
        format_currency,
        format_large_number,
    )
    from utils.zone_lookup import (
        MANHATTAN_CBD_ZONES,
        load_zone_lookup,
    )
    return (
        COMPANY_COLORS,
        HVFHS_COMPANIES,
        MANHATTAN_CBD_ZONES,
        format_currency,
        format_large_number,
        load_zone_lookup,
    )


@app.cell
def _(duckdb):
    conn = duckdb.connect()
    return (conn,)


@app.cell
def _(mo):
    analysis_options = mo.ui.dictionary(
        {
            "sample_pct": mo.ui.slider(
                start=1, stop=100, step=1, value=5, label="Sample % (HVFHS is large!)"
            ),
            "include_dec_2024": mo.ui.checkbox(
                label="Include Dec 2024 for YoY comparison", value=True
            ),
        }
    )

    mo.hstack(
        [
            analysis_options["sample_pct"],
            analysis_options["include_dec_2024"],
        ],
        gap=2,
    )
    return (analysis_options,)


@app.cell
def _(conn, mo):
    _test_urls = [
        ("Jan 2025", "fhvhv_tripdata_2025-01.parquet"),
        ("Dec 2024", "fhvhv_tripdata_2024-12.parquet"),
        ("Nov 2024", "fhvhv_tripdata_2024-11.parquet"),
        ("Oct 2024", "fhvhv_tripdata_2024-10.parquet"),
        ("Jan 2024", "fhvhv_tripdata_2024-01.parquet"),
    ]

    _base = "https://d37ci6vzurychx.cloudfront.net/trip-data"
    _results = []

    for label, filename in _test_urls:
        try:
            _count = conn.execute(
                f"SELECT COUNT(*) FROM read_parquet('{_base}/{filename}') LIMIT 1"
            ).fetchone()[0]
            _results.append(f"✅ {label}: Available")
        except Exception as e:
            _results.append(f"❌ {label}: {str(e)[:50]}")

    mo.md("\n".join(["### HVFHS File Availability"] + _results))
    return


@app.cell
def _(HVFHS_COMPANIES, analysis_options, datetime, duckdb, mo, pl):
    _sample_pct = analysis_options.value["sample_pct"]
    _sample_clause = f"USING SAMPLE {_sample_pct} PERCENT" if _sample_pct < 100 else ""

    # Fresh connection for HVFHS
    _hvfhs_conn = duckdb.connect()

    # Load Jan 2025
    _hvfhs_jan = _hvfhs_conn.execute(f"""
        SELECT 
            hvfhs_license_num,
            dispatching_base_num,
            request_datetime,
            pickup_datetime,
            dropoff_datetime,
            PULocationID,
            DOLocationID,
            trip_miles,
            trip_time,
            base_passenger_fare,
            tolls,
            bcf,
            sales_tax,
            congestion_surcharge,
            airport_fee,
            tips,
            driver_pay,
            shared_request_flag,
            shared_match_flag,
            wav_request_flag,
            wav_match_flag,
            cbd_congestion_fee
        FROM read_parquet('data/fhvhv_tripdata_2025-01.parquet')
        WHERE base_passenger_fare > 0
          AND trip_miles > 0
        {_sample_clause}
    """).pl()

    # Load Dec 2024 if selected
    if analysis_options.value["include_dec_2024"]:
        _hvfhs_dec = _hvfhs_conn.execute(f"""
            SELECT 
                hvfhs_license_num,
                dispatching_base_num,
                request_datetime,
                pickup_datetime,
                dropoff_datetime,
                PULocationID,
                DOLocationID,
                trip_miles,
                trip_time,
                base_passenger_fare,
                tolls,
                bcf,
                sales_tax,
                congestion_surcharge,
                airport_fee,
                tips,
                driver_pay,
                shared_request_flag,
                shared_match_flag,
                wav_request_flag,
                wav_match_flag,
                NULL::DOUBLE as cbd_congestion_fee
            FROM read_parquet('data/fhvhv_tripdata_2024-12.parquet')
            WHERE base_passenger_fare > 0
              AND trip_miles > 0
            {_sample_clause}
        """).pl()

        hvfhs_df = pl.concat([_hvfhs_jan, _hvfhs_dec], how="diagonal")
    else:
        hvfhs_df = _hvfhs_jan

    # Add derived columns
    hvfhs_df = hvfhs_df.with_columns(
        [
            pl.col("pickup_datetime").dt.hour().alias("hour"),
            pl.col("pickup_datetime").dt.weekday().alias("weekday"),
            pl.col("pickup_datetime").dt.date().alias("trip_date"),
            pl.col("pickup_datetime").dt.day().alias("day"),
            pl.col("pickup_datetime").dt.year().alias("year"),
            pl.col("pickup_datetime").dt.month().alias("month"),
            (pl.col("pickup_datetime") >= pl.lit(datetime(2025, 1, 5))).alias("post_congestion"),
            pl.col("hvfhs_license_num").replace(HVFHS_COMPANIES).alias("company"),
        ]
    )

    _months = "Jan 2025 + Dec 2024" if analysis_options.value["include_dec_2024"] else "Jan 2025"
    mo.md(f"**HVFHS Data**: {len(hvfhs_df):,} trips loaded ({_sample_pct}% sample) - {_months}")
    return (hvfhs_df,)


@app.cell
def _(hvfhs_df, mo, pl):
    _company_counts = (
        hvfhs_df.group_by("company").agg(pl.len().alias("trips")).sort("trips", descending=True)
    )

    mo.vstack(
        [
            mo.md("### Company Distribution"),
            _company_counts,
        ]
    )
    return


@app.cell
def _(mo):
    mo.md("""
    ## Market Share Analysis
    """)
    return


@app.cell
def _(HVFHS_COMPANIES, conn, mo, pl):
    hvfhs_2024_df = conn.execute("""
        SELECT
            hvfhs_license_num,
            pickup_datetime,
            dropoff_datetime,
            PULocationID,
            DOLocationID,
            trip_miles,
            trip_time,
            base_passenger_fare,
            tolls,
            tips,
            driver_pay,
            shared_request_flag,
            shared_match_flag,
            congestion_surcharge
        FROM read_parquet('data/fhvhv_tripdata_2024-01.parquet')
        WHERE pickup_datetime >= '2024-01-01'
          AND pickup_datetime < '2024-02-01'
          AND base_passenger_fare > 0
          AND trip_miles > 0
        USING SAMPLE 5 PERCENT
    """).pl()

    hvfhs_2024_df = hvfhs_2024_df.with_columns(
        [
            pl.col("pickup_datetime").dt.hour().alias("hour"),
            pl.col("pickup_datetime").dt.weekday().alias("weekday"),
            pl.col("pickup_datetime").dt.date().alias("trip_date"),
            pl.col("pickup_datetime").dt.day().alias("day"),
            pl.lit(2024).alias("year"),
            pl.col("hvfhs_license_num").replace(HVFHS_COMPANIES).alias("company"),
        ]
    )

    mo.md(f"**Jan 2024 HVFHS baseline**: {len(hvfhs_2024_df):,} trips loaded (5% sample)")
    return (hvfhs_2024_df,)


@app.cell
def _(COMPANY_COLORS, hvfhs_df, mo, pl, px):
    _market_share = (
        hvfhs_df.filter(pl.col("post_congestion"))
        .group_by("company")
        .agg(pl.len().alias("trips"))
        .with_columns((pl.col("trips").cast(pl.Float64) / pl.col("trips").sum() * 100).alias("pct"))
        .sort("trips", descending=True)
    )

    fig_market = px.pie(
        _market_share.to_pandas(),
        values="trips",
        names="company",
        title="HVFHS Market Share (Jan 2025)",
        color="company",
        color_discrete_map=COMPANY_COLORS,
        hole=0.4,
    )

    mo.vstack(
        [
            fig_market,
            _market_share,
        ]
    )
    return


@app.cell
def _(COMPANY_COLORS, hvfhs_df, mo, pl, px):
    _daily_share = (
        hvfhs_df.filter(pl.col("year") == 2025)
        .group_by(["trip_date", "company"])
        .agg(pl.len().alias("trips"))
        .sort(["trip_date", "company"])
    )

    fig_daily = px.area(
        _daily_share.to_pandas(),
        x="trip_date",
        y="trips",
        color="company",
        title="Daily Trip Volume by Company (Jan 2025)",
        labels={"trip_date": "Date", "trips": "Trips", "company": "Company"},
        color_discrete_map=COMPANY_COLORS,
    )

    # Manual vline using add_shape instead
    fig_daily.add_shape(
        type="line",
        x0="2025-01-05",
        x1="2025-01-05",
        y0=0,
        y1=1,
        yref="paper",
        line=dict(dash="dash", color="black", width=1),
    )
    fig_daily.add_annotation(
        x="2025-01-05",
        y=1,
        yref="paper",
        text="Congestion Pricing",
        showarrow=False,
        yshift=10,
    )

    mo.vstack(
        [
            fig_daily,
        ]
    )
    return


@app.cell
def _(COMPANY_COLORS, hvfhs_df, pl, px):
    _hourly = (
        hvfhs_df.filter(pl.col("post_congestion"))
        .group_by(["hour", "company"])
        .agg(pl.len().alias("trips"))
        .sort(["hour", "company"])
    )

    fig_hourly = px.line(
        _hourly.to_pandas(),
        x="hour",
        y="trips",
        color="company",
        title="Hourly Trip Pattern by Company",
        labels={"hour": "Hour of Day", "trips": "Trips"},
        color_discrete_map=COMPANY_COLORS,
        markers=True,
    )

    fig_hourly.add_vrect(x0=7, x1=9, fillcolor="gray", opacity=0.1, annotation_text="AM Rush")
    fig_hourly.add_vrect(x0=17, x1=19, fillcolor="gray", opacity=0.1, annotation_text="PM Rush")
    fig_hourly.update_layout(xaxis=dict(tickmode="linear", dtick=2))

    fig_hourly
    return


@app.cell
def _(COMPANY_COLORS, hvfhs_df, load_zone_lookup, pl, px):
    _zones = load_zone_lookup("data/taxi_zone_lookup.csv")

    _borough_company = (
        hvfhs_df.filter(pl.col("post_congestion"))
        .join(
            _zones.select(["LocationID", "Borough"]),
            left_on="PULocationID",
            right_on="LocationID",
            how="left",
        )
        .group_by(["Borough", "company"])
        .agg(pl.len().alias("trips"))
        .filter(pl.col("Borough").is_not_null())
    )

    fig_borough = px.bar(
        _borough_company.to_pandas(),
        x="Borough",
        y="trips",
        color="company",
        barmode="group",
        title="Pickup Borough by Company",
        labels={"Borough": "Borough", "trips": "Trips"},
        color_discrete_map=COMPANY_COLORS,
    )

    fig_borough
    return


@app.cell
def _(mo):
    mo.md("""
    ## Pricing Analysis
    """)
    return


@app.cell
def _(COMPANY_COLORS, hvfhs_df, mo, pl, px):
    _driver_analysis = (
        hvfhs_df.filter(pl.col("post_congestion") & (pl.col("driver_pay") > 0))
        .with_columns(
            [
                # Total passenger cost (what rider pays minus tips which go to driver)
                (
                    pl.col("base_passenger_fare")
                    + pl.col("tolls").fill_null(0)
                    + pl.col("bcf").fill_null(0)
                    + pl.col("sales_tax").fill_null(0)
                    + pl.col("congestion_surcharge").fill_null(0)
                    + pl.col("cbd_congestion_fee").fill_null(0)
                    + pl.col("airport_fee").fill_null(0)
                ).alias("total_passenger_cost"),
            ]
        )
        .with_columns(
            [
                (pl.col("driver_pay") / pl.col("total_passenger_cost") * 100).alias("driver_pct"),
            ]
        )
        .group_by("company")
        .agg(
            [
                pl.col("driver_pay").mean().alias("avg_driver_pay"),
                pl.col("total_passenger_cost").mean().alias("avg_passenger_cost"),
                pl.col("driver_pct").mean().alias("avg_driver_pct"),
            ]
        )
    )

    _fare_components = (
        hvfhs_df.filter(pl.col("post_congestion"))
        .group_by("company")
        .agg(
            [
                pl.col("base_passenger_fare").mean().alias("Base Fare"),
                pl.col("tolls").fill_null(0).mean().alias("Tolls"),
                pl.col("tips").fill_null(0).mean().alias("Tips"),
                pl.col("congestion_surcharge").fill_null(0).mean().alias("Congestion Surcharge"),
                pl.col("cbd_congestion_fee").fill_null(0).mean().alias("CBD Fee"),
                pl.col("airport_fee").fill_null(0).mean().alias("Airport Fee"),
                pl.col("bcf").fill_null(0).mean().alias("BCF"),
                pl.col("sales_tax").fill_null(0).mean().alias("Sales Tax"),
            ]
        )
    )

    # Melt for stacked bar
    _melted = _fare_components.unpivot(
        index="company",
        variable_name="component",
        value_name="amount",
    )

    fig_components = px.bar(
        _melted.to_pandas(),
        x="company",
        y="amount",
        color="component",
        title="Average Fare Components by Company",
        labels={"company": "Company", "amount": "Amount ($)"},
        barmode="stack",
    )

    mo.vstack(
        [
            fig_components,
            mo.md("*BCF = Black Car Fund, a per-ride surcharge for driver benefits*"),
        ]
    )

    fig_driver = px.bar(
        _driver_analysis.to_pandas(),
        x="company",
        y="avg_driver_pct",
        color="company",
        title="Driver Pay as % of Passenger Cost (excl. tips)",
        labels={"company": "Company", "avg_driver_pct": "Driver %"},
        color_discrete_map=COMPANY_COLORS,
        text="avg_driver_pct",
    )
    fig_driver.update_traces(texttemplate="%{text:.1f}%", textposition="outside")

    mo.vstack(
        [
            fig_driver,
            _driver_analysis.with_columns(
                [
                    pl.col("avg_driver_pay").round(2),
                    pl.col("avg_passenger_cost").round(2),
                    pl.col("avg_driver_pct").round(1),
                ]
            ),
            mo.callout(
                mo.md(
                    "Driver pay % excludes tips (which go directly to drivers) and tolls (reimbursed separately)"
                ),
                kind="info",
            ),
        ]
    )
    return


@app.cell
def _(COMPANY_COLORS, hvfhs_df, mo, pl, px):
    _per_mile = (
        hvfhs_df.filter(
            pl.col("post_congestion")
            & (pl.col("trip_miles") >= 0.5)
            & (pl.col("trip_miles") <= 30)
            & (pl.col("base_passenger_fare") > 0)
        )
        .with_columns((pl.col("base_passenger_fare") / pl.col("trip_miles")).alias("fare_per_mile"))
        .filter((pl.col("fare_per_mile") > 0) & (pl.col("fare_per_mile") < 50))
        .group_by("company")
        .agg(
            [
                pl.col("fare_per_mile").mean().alias("avg_per_mile"),
                pl.col("fare_per_mile").median().alias("median_per_mile"),
            ]
        )
    )

    fig_per_mile = px.bar(
        _per_mile.to_pandas(),
        x="company",
        y="avg_per_mile",
        color="company",
        title="Average Fare per Mile by Company",
        labels={"company": "Company", "avg_per_mile": "$/mile"},
        color_discrete_map=COMPANY_COLORS,
        text="avg_per_mile",
    )
    fig_per_mile.update_traces(texttemplate="$%{text:.2f}", textposition="outside")

    mo.vstack(
        [
            fig_per_mile,
            _per_mile.with_columns(
                [
                    pl.col("avg_per_mile").round(2),
                    pl.col("median_per_mile").round(2),
                ]
            ),
        ]
    )
    return


@app.cell
def _(COMPANY_COLORS, hvfhs_df, mo, pl, px):
    tip_analysis = (
        hvfhs_df.filter(pl.col("post_congestion") & (pl.col("base_passenger_fare") > 0))
        .with_columns(
            (pl.col("tips").fill_null(0) / pl.col("base_passenger_fare") * 100).alias("tip_pct")
        )
        .group_by("company")
        .agg(
            [
                pl.len().alias("trips"),
                (pl.col("tips") > 0).sum().alias("trips_with_tip"),
                pl.col("tips").fill_null(0).mean().alias("avg_tip"),
                pl.col("tip_pct").mean().alias("avg_tip_pct"),
            ]
        )
        .with_columns(
            (pl.col("trips_with_tip").cast(pl.Float64) / pl.col("trips") * 100).alias("pct_tipped")
        )
    )

    fig_tip = px.bar(
        tip_analysis.to_pandas(),
        x="company",
        y="pct_tipped",
        color="company",
        title="% of Trips with Tips by Company",
        labels={"company": "Company", "pct_tipped": "% Tipped"},
        color_discrete_map=COMPANY_COLORS,
        text="pct_tipped",
    )
    fig_tip.update_traces(texttemplate="%{text:.1f}%", textposition="outside")

    mo.vstack(
        [
            fig_tip,
            tip_analysis.with_columns(
                [
                    pl.col("avg_tip").round(2),
                    pl.col("avg_tip_pct").round(1),
                    pl.col("pct_tipped").round(1),
                ]
            ).select(["company", "trips", "pct_tipped", "avg_tip", "avg_tip_pct"]),
            mo.md("*Unlike taxis, all rideshare tips are captured electronically*"),
        ]
    )
    return


@app.cell
def _(mo):
    mo.md("""
    ## Shared Rides Analysis
    """)
    return


@app.cell
def _(COMPANY_COLORS, hvfhs_df, mo, pl, px):
    _shared_requests = (
        hvfhs_df.filter(pl.col("post_congestion"))
        .group_by("company")
        .agg(
            [
                pl.len().alias("total_trips"),
                (pl.col("shared_request_flag") == "Y").sum().alias("shared_requested"),
            ]
        )
        .with_columns(
            (pl.col("shared_requested").cast(pl.Float64) / pl.col("total_trips") * 100).alias(
                "request_pct"
            )
        )
    )

    fig_shared_req = px.bar(
        _shared_requests.to_pandas(),
        x="company",
        y="request_pct",
        color="company",
        title="% of Trips Requesting Shared/Pool Ride",
        labels={"company": "Company", "request_pct": "% Requested Shared"},
        color_discrete_map=COMPANY_COLORS,
        text="request_pct",
    )
    fig_shared_req.update_traces(texttemplate="%{text:.1f}%", textposition="outside")

    mo.vstack(
        [
            fig_shared_req,
            _shared_requests.with_columns(pl.col("request_pct").round(1)),
        ]
    )
    return


@app.cell
def _(COMPANY_COLORS, hvfhs_df, mo, pl, px):
    _match_rate = (
        hvfhs_df.filter(pl.col("post_congestion") & (pl.col("shared_request_flag") == "Y"))
        .group_by("company")
        .agg(
            [
                pl.len().alias("shared_requested"),
                (pl.col("shared_match_flag") == "Y").sum().alias("shared_matched"),
            ]
        )
        .with_columns(
            (pl.col("shared_matched").cast(pl.Float64) / pl.col("shared_requested") * 100).alias(
                "match_pct"
            )
        )
    )

    fig_match = px.bar(
        _match_rate.to_pandas(),
        x="company",
        y="match_pct",
        color="company",
        title="Shared Ride Match Success Rate",
        labels={"company": "Company", "match_pct": "% Matched"},
        color_discrete_map=COMPANY_COLORS,
        text="match_pct",
    )
    fig_match.update_traces(texttemplate="%{text:.1f}%", textposition="outside")

    mo.vstack(
        [
            fig_match,
            _match_rate.with_columns(pl.col("match_pct").round(1)),
            mo.callout(
                mo.md(
                    "**Note**: Lyft flags rides where shared was requested but NOT matched, so Lyft's numbers may differ"
                ),
                kind="info",
            ),
        ]
    )
    return


@app.cell
def _(hvfhs_df, mo, pl):
    _savings = (
        hvfhs_df.filter(
            pl.col("post_congestion")
            & (pl.col("shared_request_flag") == "Y")
            & (pl.col("trip_miles") >= 0.5)
            & (pl.col("trip_miles") <= 15)
        )
        .with_columns((pl.col("base_passenger_fare") / pl.col("trip_miles")).alias("fare_per_mile"))
        .group_by("shared_match_flag")
        .agg(
            [
                pl.len().alias("trips"),
                pl.col("base_passenger_fare").mean().alias("avg_fare"),
                pl.col("trip_miles").mean().alias("avg_miles"),
                pl.col("fare_per_mile").mean().alias("avg_per_mile"),
            ]
        )
        .with_columns(
            pl.when(pl.col("shared_match_flag") == "Y")
            .then(pl.lit("Matched"))
            .otherwise(pl.lit("Not Matched"))
            .alias("status")
        )
    )

    mo.vstack(
        [
            mo.md("### Shared Ride Savings (for those who requested)"),
            _savings.select(
                ["status", "trips", "avg_fare", "avg_miles", "avg_per_mile"]
            ).with_columns(
                [
                    pl.col("avg_fare").round(2),
                    pl.col("avg_miles").round(1),
                    pl.col("avg_per_mile").round(2),
                ]
            ),
            mo.md(
                "*Compare 'Matched' vs 'Not Matched' to estimate savings from successful pooling*"
            ),
        ]
    )
    return


@app.cell
def _(hvfhs_df, mo, pl, px):
    _shared_hourly = (
        hvfhs_df.filter(pl.col("post_congestion"))
        .group_by("hour")
        .agg(
            [
                pl.len().alias("total"),
                (pl.col("shared_request_flag") == "Y").sum().alias("shared"),
            ]
        )
        .with_columns(
            (pl.col("shared").cast(pl.Float64) / pl.col("total") * 100).alias("shared_pct")
        )
        .sort("hour")
    )

    fig_shared_hour = px.line(
        _shared_hourly.to_pandas(),
        x="hour",
        y="shared_pct",
        title="Shared Ride Request Rate by Hour",
        labels={"hour": "Hour", "shared_pct": "% Requesting Shared"},
        markers=True,
    )

    fig_shared_hour.add_vrect(x0=7, x1=9, fillcolor="gray", opacity=0.1, annotation_text="AM Rush")
    fig_shared_hour.add_vrect(
        x0=17, x1=19, fillcolor="gray", opacity=0.1, annotation_text="PM Rush"
    )

    mo.vstack(
        [
            fig_shared_hour,
            mo.md("*Commuters during rush hours may be more price-sensitive and request pooling*"),
        ]
    )
    return


@app.cell
def _(mo):
    mo.md("""
    ## Wheelchair Accessible Vehicles (WAV)
    """)
    return


@app.cell
def _(COMPANY_COLORS, hvfhs_df, mo, pl, px):
    _wav_analysis = (
        hvfhs_df.filter(pl.col("post_congestion"))
        .group_by("company")
        .agg(
            [
                pl.len().alias("total_trips"),
                (pl.col("wav_request_flag") == "Y").sum().alias("wav_requested"),
                ((pl.col("wav_request_flag") == "Y") & (pl.col("wav_match_flag") == "Y"))
                .sum()
                .alias("wav_matched"),
            ]
        )
        .with_columns(
            [
                (pl.col("wav_requested").cast(pl.Float64) / pl.col("total_trips") * 100).alias(
                    "request_pct"
                ),
                (pl.col("wav_matched").cast(pl.Float64) / pl.col("wav_requested") * 100).alias(
                    "match_pct"
                ),
            ]
        )
    )

    fig_wav = px.bar(
        _wav_analysis.to_pandas(),
        x="company",
        y="match_pct",
        color="company",
        title="WAV Match Rate (% of WAV requests fulfilled)",
        labels={"company": "Company", "match_pct": "% Matched"},
        color_discrete_map=COMPANY_COLORS,
        text="match_pct",
    )
    fig_wav.update_traces(texttemplate="%{text:.1f}%", textposition="outside")

    mo.vstack(
        [
            fig_wav,
            _wav_analysis.with_columns(
                [
                    pl.col("request_pct").round(2),
                    pl.col("match_pct").round(1),
                ]
            ).select(
                [
                    "company",
                    "total_trips",
                    "wav_requested",
                    "wav_matched",
                    "request_pct",
                    "match_pct",
                ]
            ),
            mo.callout(
                mo.md(
                    "WAV availability is critical for accessibility. Low match rates indicate gaps in service."
                ),
                kind="info",
            ),
        ]
    )
    return


@app.cell
def _(hvfhs_df, mo, pl):
    _wait_comparison = (
        hvfhs_df.filter(
            pl.col("post_congestion")
            & pl.col("request_datetime").is_not_null()
            & pl.col("pickup_datetime").is_not_null()
        )
        .with_columns(
            (
                (pl.col("pickup_datetime") - pl.col("request_datetime")).dt.total_seconds() / 60
            ).alias("wait_mins")
        )
        .filter((pl.col("wait_mins") > 0) & (pl.col("wait_mins") < 60))
        .group_by("wav_request_flag")
        .agg(
            [
                pl.len().alias("trips"),
                pl.col("wait_mins").mean().alias("avg_wait"),
                pl.col("wait_mins").median().alias("median_wait"),
            ]
        )
        .with_columns(
            pl.when(pl.col("wav_request_flag") == "Y")
            .then(pl.lit("WAV Requested"))
            .otherwise(pl.lit("Standard"))
            .alias("type")
        )
    )

    mo.vstack(
        [
            mo.md("### Wait Time: WAV vs Standard Trips"),
            _wait_comparison.select(["type", "trips", "avg_wait", "median_wait"]).with_columns(
                [
                    pl.col("avg_wait").round(1),
                    pl.col("median_wait").round(1),
                ]
            ),
            mo.md("*Longer WAV wait times indicate accessibility service gaps*"),
        ]
    )
    return


@app.cell
def _(COMPANY_COLORS, hvfhs_df, mo, pl, px):
    _cbd_by_company = (
        hvfhs_df.filter(pl.col("post_congestion"))
        .group_by("company")
        .agg(
            [
                pl.len().alias("total_trips"),
                (pl.col("cbd_congestion_fee").fill_null(0) > 0).sum().alias("trips_with_fee"),
            ]
        )
        .with_columns(
            (pl.col("trips_with_fee").cast(pl.Float64) / pl.col("total_trips") * 100).alias(
                "pct_with_fee"
            )
        )
    )

    fig_cbd_company = px.bar(
        _cbd_by_company.to_pandas(),
        x="company",
        y="pct_with_fee",
        color="company",
        title="% of Trips with CBD Fee by Company (Post Jan 5)",
        labels={"company": "Company", "pct_with_fee": "% with Fee"},
        color_discrete_map=COMPANY_COLORS,
        text="pct_with_fee",
    )
    fig_cbd_company.update_traces(texttemplate="%{text:.1f}%", textposition="outside")

    mo.vstack(
        [
            fig_cbd_company,
            _cbd_by_company.with_columns(pl.col("pct_with_fee").round(1)),
        ]
    )
    return


@app.cell
def _(hvfhs_df, mo, pl):
    _cbd_burden = (
        hvfhs_df.filter(pl.col("post_congestion") & (pl.col("cbd_congestion_fee").fill_null(0) > 0))
        .with_columns(
            [
                (
                    pl.col("base_passenger_fare")
                    + pl.col("tolls").fill_null(0)
                    + pl.col("tips").fill_null(0)
                    + pl.col("congestion_surcharge").fill_null(0)
                    + pl.col("cbd_congestion_fee").fill_null(0)
                ).alias("total_cost"),
            ]
        )
        .with_columns(
            (pl.col("cbd_congestion_fee") / pl.col("total_cost") * 100).alias("cbd_pct_of_total")
        )
    )

    _burden_by_distance = (
        _cbd_burden.with_columns(
            pl.when(pl.col("trip_miles") < 2)
            .then(pl.lit("Short (<2 mi)"))
            .when(pl.col("trip_miles") < 5)
            .then(pl.lit("Medium (2-5 mi)"))
            .otherwise(pl.lit("Long (5+ mi)"))
            .alias("distance_bucket")
        )
        .group_by("distance_bucket")
        .agg(
            [
                pl.len().alias("trips"),
                pl.col("cbd_congestion_fee").mean().alias("avg_fee"),
                pl.col("total_cost").mean().alias("avg_total"),
                pl.col("cbd_pct_of_total").mean().alias("avg_cbd_pct"),
            ]
        )
    )

    mo.vstack(
        [
            mo.md("### CBD Fee Burden by Trip Distance"),
            _burden_by_distance.with_columns(
                [
                    pl.col("avg_fee").round(2),
                    pl.col("avg_total").round(2),
                    pl.col("avg_cbd_pct").round(1),
                ]
            ),
            mo.callout(
                mo.md("The $1.50 CBD fee is a larger % of short trips — a regressive impact"),
                kind="warn",
            ),
        ]
    )
    return


@app.cell
def _(MANHATTAN_CBD_ZONES, hvfhs_2024_df, hvfhs_df, mo, pl):
    _cbd_zones = set(MANHATTAN_CBD_ZONES)

    # 2025 CBD analysis (post-congestion)
    _hvfhs_2025_cbd = (
        hvfhs_df.filter(pl.col("post_congestion"))
        .with_columns(
            (
                pl.col("PULocationID").is_in(_cbd_zones) | pl.col("DOLocationID").is_in(_cbd_zones)
            ).alias("cbd_trip")
        )
        .group_by("cbd_trip")
        .agg(pl.len().alias("trips_2025"))
    )

    # 2024 CBD analysis (same period: Jan 5-31)
    _hvfhs_2024_cbd = (
        hvfhs_2024_df.filter(pl.col("day") >= 5)
        .with_columns(
            (
                pl.col("PULocationID").is_in(_cbd_zones) | pl.col("DOLocationID").is_in(_cbd_zones)
            ).alias("cbd_trip")
        )
        .group_by("cbd_trip")
        .agg(pl.len().alias("trips_2024"))
    )

    hvfhs_cbd_yoy = _hvfhs_2025_cbd.join(_hvfhs_2024_cbd, on="cbd_trip", how="full").with_columns(
        [
            (
                (pl.col("trips_2025").cast(pl.Float64) - pl.col("trips_2024").cast(pl.Float64))
                / pl.col("trips_2024").cast(pl.Float64)
                * 100
            ).alias("change_pct"),
            pl.when(pl.col("cbd_trip"))
            .then(pl.lit("CBD Trip"))
            .otherwise(pl.lit("Non-CBD"))
            .alias("trip_type"),
        ]
    )

    mo.vstack(
        [
            mo.md("### HVFHS CBD vs Non-CBD: Year-over-Year (Jan 5-31)"),
            hvfhs_cbd_yoy.select(
                ["trip_type", "trips_2024", "trips_2025", "change_pct"]
            ).with_columns(pl.col("change_pct").round(1)),
            mo.md("*Compare CBD trip change to assess if riders are avoiding Manhattan*"),
        ]
    )
    return


@app.cell
def _(mo):
    mo.md("""
    ## Trip Timing Analysis
    """)
    return


@app.cell
def _(COMPANY_COLORS, hvfhs_df, mo, pl, px):
    _wait_by_company = (
        hvfhs_df.filter(
            pl.col("post_congestion")
            & pl.col("request_datetime").is_not_null()
            & pl.col("pickup_datetime").is_not_null()
        )
        .with_columns(
            (
                (pl.col("pickup_datetime") - pl.col("request_datetime")).dt.total_seconds() / 60
            ).alias("wait_mins")
        )
        .filter((pl.col("wait_mins") > 0) & (pl.col("wait_mins") < 60))
        .group_by("company")
        .agg(
            [
                pl.len().alias("trips"),
                pl.col("wait_mins").mean().alias("avg_wait"),
                pl.col("wait_mins").median().alias("median_wait"),
                pl.col("wait_mins").quantile(0.9).alias("p90_wait"),
            ]
        )
    )

    fig_wait = px.bar(
        _wait_by_company.to_pandas(),
        x="company",
        y="avg_wait",
        color="company",
        title="Average Wait Time by Company (Request to Pickup)",
        labels={"company": "Company", "avg_wait": "Avg Wait (mins)"},
        color_discrete_map=COMPANY_COLORS,
        text="avg_wait",
    )
    fig_wait.update_traces(texttemplate="%{text:.1f} min", textposition="outside")

    mo.vstack(
        [
            fig_wait,
            _wait_by_company.with_columns(
                [
                    pl.col("avg_wait").round(1),
                    pl.col("median_wait").round(1),
                    pl.col("p90_wait").round(1),
                ]
            ),
        ]
    )
    return


@app.cell
def _(hvfhs_df, load_zone_lookup, mo, pl, px):
    _zones = load_zone_lookup("data/taxi_zone_lookup.csv")

    _wait_heatmap = (
        hvfhs_df.filter(pl.col("post_congestion") & pl.col("request_datetime").is_not_null())
        .with_columns(
            (
                (pl.col("pickup_datetime") - pl.col("request_datetime")).dt.total_seconds() / 60
            ).alias("wait_mins")
        )
        .filter((pl.col("wait_mins") > 0) & (pl.col("wait_mins") < 60))
        .join(
            _zones.select(["LocationID", "Borough"]),
            left_on="PULocationID",
            right_on="LocationID",
            how="left",
        )
        .filter(pl.col("Borough").is_not_null())
        .group_by(["Borough", "hour"])
        .agg(pl.col("wait_mins").mean().alias("avg_wait"))
    )

    _pivot = _wait_heatmap.pivot(values="avg_wait", index="Borough", on="hour").fill_null(0)

    _boroughs = ["Manhattan", "Brooklyn", "Queens", "Bronx", "Staten Island"]
    _borough_order = [b for b in _boroughs if b in _pivot["Borough"].to_list()]

    fig_heatmap = px.imshow(
        _pivot.filter(pl.col("Borough").is_in(_borough_order))
        .sort(
            pl.col("Borough").map_elements(
                lambda x: _borough_order.index(x) if x in _borough_order else 99,
                return_dtype=pl.Int64,
            )
        )
        .select(pl.exclude("Borough"))
        .to_numpy(),
        x=list(range(24)),
        y=_borough_order,
        labels=dict(x="Hour", y="Borough", color="Wait (min)"),
        title="Average Wait Time: Borough × Hour",
        color_continuous_scale="YlOrRd",
        aspect="auto",
    )

    mo.vstack(
        [
            fig_heatmap,
            mo.md("*Darker = longer wait times. Identify underserved areas/times.*"),
        ]
    )
    return


@app.cell
def _(COMPANY_COLORS, hvfhs_df, mo, pl, px):
    _speed_by_company = (
        hvfhs_df.filter(
            pl.col("post_congestion")
            & (pl.col("trip_time") > 60)
            & (pl.col("trip_time") < 10800)
            & (pl.col("trip_miles") > 0.5)
        )
        .with_columns((pl.col("trip_miles") / (pl.col("trip_time") / 3600)).alias("speed_mph"))
        .filter((pl.col("speed_mph") > 1) & (pl.col("speed_mph") < 60))
        .group_by("company")
        .agg(
            [
                pl.col("speed_mph").mean().alias("avg_speed"),
                pl.col("speed_mph").median().alias("median_speed"),
            ]
        )
    )

    fig_speed = px.bar(
        _speed_by_company.to_pandas(),
        x="company",
        y="avg_speed",
        color="company",
        title="Average Trip Speed by Company",
        labels={"company": "Company", "avg_speed": "Avg Speed (mph)"},
        color_discrete_map=COMPANY_COLORS,
        text="avg_speed",
    )
    fig_speed.update_traces(texttemplate="%{text:.1f} mph", textposition="outside")

    mo.vstack(
        [
            fig_speed,
            mo.callout(
                mo.md(
                    "Speed should be similar across companies (same traffic). Differences may indicate routing efficiency."
                ),
                kind="info",
            ),
        ]
    )
    return


@app.cell
def _(mo):
    mo.md("""
    ## Company Comparison Dashboard
    """)
    return


@app.cell
def _(HVFHS_COMPANIES, mo):
    company_selector = mo.ui.multiselect(
        options=list(HVFHS_COMPANIES.values()),
        value=["Uber", "Lyft"],
        label="Select companies to compare",
    )
    company_selector
    return (company_selector,)


@app.cell
def _(company_selector, format_currency, hvfhs_df, mo, pl):
    _selected = company_selector.value

    if len(_selected) == 0:
        output = mo.callout(mo.md("Select at least one company"), kind="warn")
    else:
        _comparison = (
            hvfhs_df.filter(pl.col("post_congestion") & pl.col("company").is_in(_selected))
            .with_columns(
                [
                    (
                        (pl.col("pickup_datetime") - pl.col("request_datetime")).dt.total_seconds()
                        / 60
                    ).alias("wait_mins"),
                    (pl.col("tips").fill_null(0) / pl.col("base_passenger_fare") * 100).alias(
                        "tip_pct"
                    ),
                ]
            )
            .group_by("company")
            .agg(
                [
                    pl.len().alias("trips"),
                    pl.col("base_passenger_fare").mean().alias("avg_fare"),
                    pl.col("wait_mins")
                    .filter((pl.col("wait_mins") > 0) & (pl.col("wait_mins") < 60))
                    .mean()
                    .alias("avg_wait"),
                    pl.col("tip_pct").mean().alias("avg_tip_pct"),
                    (pl.col("shared_request_flag") == "Y").mean().alias("shared_rate"),
                    (pl.col("cbd_congestion_fee").fill_null(0) > 0).mean().alias("cbd_rate"),
                ]
            )
            .with_columns(
                [
                    (pl.col("shared_rate") * 100).alias("shared_pct"),
                    (pl.col("cbd_rate") * 100).alias("cbd_pct"),
                ]
            )
        )

        _cards = []
        for row in _comparison.iter_rows(named=True):
            _cards.append(
                mo.vstack(
                    [
                        mo.md(f"### {row['company']}"),
                        mo.stat(label="Trips", value=f"{row['trips']:,}"),
                        mo.stat(label="Avg Fare", value=format_currency(row["avg_fare"])),
                        mo.stat(
                            label="Avg Wait",
                            value=f"{row['avg_wait']:.1f} min" if row["avg_wait"] else "N/A",
                        ),
                        mo.stat(label="Avg Tip %", value=f"{row['avg_tip_pct']:.1f}%"),
                        mo.stat(label="Shared Request %", value=f"{row['shared_pct']:.1f}%"),
                        mo.stat(label="CBD Trip %", value=f"{row['cbd_pct']:.1f}%"),
                    ]
                )
            )

        output = mo.hstack(_cards, justify="space-around")

    output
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
    hvfhs_2024_df,
    hvfhs_df,
    mo,
    pl,
):
    _cbd_zones = set(MANHATTAN_CBD_ZONES)

    # 2025 stats
    _h25 = hvfhs_df.filter(pl.col("post_congestion"))
    _h25_trips = len(_h25)
    _h25_fare = _h25["base_passenger_fare"].mean()
    _h25_cbd_pct = (
        _h25.filter(pl.col("cbd_congestion_fee").fill_null(0) > 0).height / _h25_trips * 100
    )

    # 2024 stats
    _h24 = hvfhs_2024_df.filter(pl.col("day") >= 5)
    _h24_trips = len(_h24)
    _trip_change = (_h25_trips - _h24_trips) / _h24_trips * 100

    # Market share
    _uber_share = _h25.filter(pl.col("company") == "Uber").height / _h25_trips * 100
    _lyft_share = _h25.filter(pl.col("company") == "Lyft").height / _h25_trips * 100

    mo.vstack(
        [
            mo.md("### Key Metrics (Jan 5-31, 2025)"),
            mo.hstack(
                [
                    mo.stat(label="HVFHS Trips", value=format_large_number(_h25_trips)),
                    mo.stat(label="vs 2024", value=f"{_trip_change:+.1f}%"),
                    mo.stat(label="Avg Base Fare", value=format_currency(_h25_fare)),
                    mo.stat(label="% with CBD Fee", value=f"{_h25_cbd_pct:.1f}%"),
                    mo.stat(label="Uber Share", value=f"{_uber_share:.1f}%"),
                    mo.stat(label="Lyft Share", value=f"{_lyft_share:.1f}%"),
                ],
                justify="space-around",
            ),
        ]
    )
    return


if __name__ == "__main__":
    app.run()
