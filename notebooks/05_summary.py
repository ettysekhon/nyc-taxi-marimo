"""
NYC Congestion Pricing Impact Analysis

This notebook demonstrates reactive dataflow in exploratory analysis,
using NYC taxi data to explore the impact of congestion pricing
that went into effect on January 5, 2025.

Data: NYC TLC High-Volume For-Hire Vehicle (HVFHS) trip records
      Uber, Lyft, Via trip data with detailed pricing and fees
"""

import marimo

__generated_with = "0.19.5"
app = marimo.App(width="full", app_title="NYC Congestion Pricing Impact")


@app.cell
def _():
    from datetime import datetime

    import duckdb
    import marimo as mo
    import plotly.express as px
    import plotly.graph_objects as go
    import polars as pl
    return datetime, duckdb, go, mo, pl, px


@app.cell
def _(mo):
    mo.md("""
    # NYC Congestion Pricing Impact Analysis

    **January 5, 2025** marked the launch of NYC's Congestion Relief Zone pricing —
    the first major congestion charge in the United States.

    This interactive analysis explores how the policy affected rideshare patterns
    using **22+ million** HVFHS (Uber, Lyft, Via) trip records.

    > *This notebook demonstrates **reactive dataflow** in exploratory analysis.
    > Change any input below and watch dependent computations update automatically.*
    """)
    return


@app.cell
def _(mo):
    mo.md("""
    ## Analysis Controls
    """)
    return


@app.cell
def _(mo):
    sample_slider = mo.ui.slider(
        start=1, stop=20, step=1, value=5, label="Sample % (larger = slower but more accurate)"
    )

    company_select = mo.ui.multiselect(
        options=["Uber", "Lyft", "Via"], value=["Uber", "Lyft"], label="Companies to compare"
    )

    date_range = mo.ui.dropdown(
        options={
            "Jan 2025 only": "jan_2025",
            "Dec 2024 + Jan 2025 (before/after)": "dec_jan",
        },
        value="Dec 2024 + Jan 2025 (before/after)",
        label="Date range",
    )

    mo.hstack(
        [
            mo.vstack([sample_slider, mo.md("*Adjust to balance speed vs accuracy*")]),
            mo.vstack([company_select, mo.md("*Select companies to include*")]),
            mo.vstack([date_range, mo.md("*Compare before/after congestion pricing*")]),
        ],
        justify="space-around",
        gap=2,
    )
    return company_select, date_range, sample_slider


@app.cell
def _(date_range, datetime, duckdb, mo, pl, sample_slider):
    HVFHS_COMPANIES = {
        "HV0002": "Juno",
        "HV0003": "Uber",
        "HV0004": "Via",
        "HV0005": "Lyft",
    }

    _sample_pct = sample_slider.value
    _sample_clause = f"USING SAMPLE {_sample_pct} PERCENT" if _sample_pct < 100 else ""
    _conn = duckdb.connect()

    _jan = _conn.execute(f"""
        SELECT 
            hvfhs_license_num,
            pickup_datetime,
            dropoff_datetime,
            PULocationID,
            DOLocationID,
            trip_miles,
            trip_time,
            base_passenger_fare,
            tips,
            driver_pay,
            congestion_surcharge,
            cbd_congestion_fee
        FROM read_parquet('data/fhvhv_tripdata_2025-01.parquet')
        WHERE base_passenger_fare > 0 AND trip_miles > 0
        {_sample_clause}
    """).pl()

    if date_range.value == "dec_jan":
        _dec = _conn.execute(f"""
            SELECT 
                hvfhs_license_num,
                pickup_datetime,
                dropoff_datetime,
                PULocationID,
                DOLocationID,
                trip_miles,
                trip_time,
                base_passenger_fare,
                tips,
                driver_pay,
                congestion_surcharge,
                NULL::DOUBLE as cbd_congestion_fee
            FROM read_parquet('data/fhvhv_tripdata_2024-12.parquet')
            WHERE base_passenger_fare > 0 AND trip_miles > 0
            {_sample_clause}
        """).pl()
        trips_df = pl.concat([_jan, _dec], how="diagonal")
    else:
        trips_df = _jan

    CONGESTION_START = datetime(2025, 1, 5)

    trips_df = trips_df.with_columns(
        [
            pl.col("hvfhs_license_num").replace(HVFHS_COMPANIES).alias("company"),
            pl.col("pickup_datetime").dt.hour().alias("hour"),
            pl.col("pickup_datetime").dt.weekday().alias("weekday"),
            pl.col("pickup_datetime").dt.date().alias("trip_date"),
            (pl.col("pickup_datetime") >= pl.lit(CONGESTION_START)).alias("post_congestion"),
            (pl.col("cbd_congestion_fee").fill_null(0) > 0).alias("paid_cbd_fee"),
        ]
    )

    _period = "Dec 2024 + Jan 2025" if date_range.value == "dec_jan" else "Jan 2025"
    mo.callout(
        mo.md(f"**Loaded {len(trips_df):,} trips** ({_sample_pct}% sample) — {_period}"),
        kind="success",
    )
    return (trips_df,)


@app.cell
def _(mo):
    mo.md("""
    ## Key Metrics Dashboard
    """)
    return


@app.cell
def _(company_select, mo, pl, trips_df):
    _selected = company_select.value if company_select.value else ["Uber", "Lyft"]
    filtered_df = trips_df.filter(pl.col("company").is_in(_selected))

    _total_trips = len(filtered_df)
    _total_revenue = filtered_df["base_passenger_fare"].sum()
    _total_cbd_fees = filtered_df["cbd_congestion_fee"].fill_null(0).sum()
    _pct_with_fee = (
        (filtered_df["paid_cbd_fee"].sum() / _total_trips * 100) if _total_trips > 0 else 0
    )
    _avg_fare = filtered_df["base_passenger_fare"].mean()
    _avg_tip_pct = filtered_df["tips"].sum() / filtered_df["base_passenger_fare"].sum() * 100

    mo.hstack(
        [
            mo.stat(
                value=f"{_total_trips:,}",
                label="Total Trips",
                caption=f"Selected: {', '.join(_selected)}",
            ),
            mo.stat(
                value=f"${_total_revenue / 1e6:.1f}M",
                label="Total Fares",
                caption="Base passenger fare",
            ),
            mo.stat(
                value=f"${_total_cbd_fees / 1e6:.2f}M",
                label="CBD Congestion Fees",
                caption="$1.50 per trip",
            ),
            mo.stat(
                value=f"{_pct_with_fee:.1f}%",
                label="Trips with CBD Fee",
                caption="Entered congestion zone",
            ),
            mo.stat(
                value=f"${_avg_fare:.2f}",
                label="Avg Fare",
                caption="Per trip",
            ),
            mo.stat(
                value=f"{_avg_tip_pct:.1f}%",
                label="Tip Rate",
                caption="Tips / Fare",
            ),
        ],
        justify="space-around",
    )
    return (filtered_df,)


@app.cell
def _(mo):
    mo.md("""
    ## Before vs After: January 5, 2025
    """)
    return


@app.cell
def _(date_range, datetime, filtered_df, go, mo, pl):
    if date_range.value != "dec_jan":
        _output = mo.callout(
            mo.md(
                "Select **Dec 2024 + Jan 2025** in controls above to see before/after comparison"
            ),
            kind="warn",
        )
    else:
        _daily = (
            filtered_df.group_by("trip_date")
            .agg(
                [
                    pl.len().alias("trips"),
                    pl.col("base_passenger_fare").mean().alias("avg_fare"),
                    pl.col("paid_cbd_fee").mean().alias("pct_with_fee"),
                ]
            )
            .sort("trip_date")
        )

        fig_daily = go.Figure()

        fig_daily.add_trace(
            go.Scatter(
                x=_daily["trip_date"].to_list(),
                y=_daily["trips"].to_list(),
                mode="lines+markers",
                name="Daily Trips",
                line=dict(color="#3b82f6", width=2),
                marker=dict(size=4),
            )
        )

        fig_daily.add_vline(
            x=datetime(2025, 1, 5),
            line_dash="dash",
            line_color="red",
        )

        fig_daily.add_annotation(
            x=datetime(2025, 1, 5),
            y=1,
            yref="paper",
            text="Congestion Pricing Starts",
            showarrow=False,
            yanchor="bottom",
        )

        fig_daily.update_layout(
            title="Daily Trip Volume — Before and After Congestion Pricing",
            xaxis_title="Date",
            yaxis_title="Number of Trips",
            template="plotly_white",
            height=400,
            showlegend=False,
        )

        _output = mo.ui.plotly(fig_daily)

    _output
    return


@app.cell
def _(date_range, filtered_df, mo, pl, px):
    if date_range.value == "dec_jan":
        _comparison = (
            filtered_df.group_by("post_congestion")
            .agg(
                [
                    pl.len().alias("trips"),
                    pl.col("base_passenger_fare").mean().alias("avg_fare"),
                    pl.col("trip_miles").mean().alias("avg_distance"),
                    (pl.col("tips") / pl.col("base_passenger_fare")).mean().alias("tip_rate"),
                ]
            )
            .with_columns(
                pl.when(pl.col("post_congestion"))
                .then(pl.lit("After (Jan 5+)"))
                .otherwise(pl.lit("Before (Dec/Early Jan)"))
                .alias("period")
            )
            .sort("post_congestion")
        )

        fig_compare = px.bar(
            _comparison.to_pandas(),
            x="period",
            y=["avg_fare", "avg_distance"],
            barmode="group",
            title="Average Fare and Distance: Before vs After",
            color_discrete_sequence=["#3b82f6", "#10b981"],
            labels={"value": "Amount", "variable": "Metric"},
        )
        fig_compare.update_layout(template="plotly_white", height=350)

        _output = mo.ui.plotly(fig_compare)
    else:
        _output = mo.md("")

    _output
    return


@app.cell
def _(mo):
    mo.md("""
    ## Market Share by Company
    """)
    return


@app.cell
def _(filtered_df, mo, pl, px):
    _market_share = (
        filtered_df.group_by("company")
        .agg(pl.len().alias("trips"))
        .with_columns((pl.col("trips") / pl.col("trips").sum() * 100).alias("share"))
        .sort("trips", descending=True)
    )

    fig_market = px.pie(
        _market_share.to_pandas(),
        values="trips",
        names="company",
        title="Trip Volume by Company",
        color_discrete_sequence=px.colors.qualitative.Set2,
        hole=0.4,
    )
    fig_market.update_traces(textposition="inside", textinfo="percent+label")
    fig_market.update_layout(template="plotly_white", height=400)

    mo.hstack(
        [
            mo.ui.plotly(fig_market),
            mo.vstack(
                [
                    mo.md("### Market Share"),
                    _market_share.select(["company", "trips", "share"]),
                ]
            ),
        ]
    )
    return


@app.cell
def _(mo):
    mo.md("""
    ## Hourly Demand Patterns
    """)
    return


@app.cell
def _(filtered_df, mo, pl, px):
    _hourly = (
        filtered_df.group_by(["hour", "company"])
        .agg(pl.len().alias("trips"))
        .sort(["company", "hour"])
    )

    fig_hourly = px.line(
        _hourly.to_pandas(),
        x="hour",
        y="trips",
        color="company",
        title="Trips by Hour of Day",
        markers=True,
        color_discrete_sequence=px.colors.qualitative.Set2,
    )
    fig_hourly.update_layout(
        template="plotly_white",
        height=400,
        xaxis=dict(tickmode="linear", dtick=2),
        xaxis_title="Hour of Day",
        yaxis_title="Number of Trips",
    )

    mo.ui.plotly(fig_hourly)
    return


@app.cell
def _(mo):
    mo.md("""
    ## Congestion Fee Impact
    """)
    return


@app.cell
def _(filtered_df, mo, pl, px):
    _cbd_trips = filtered_df.filter(
        (pl.col("post_congestion") == True) & (pl.col("cbd_congestion_fee").is_not_null())
    )

    if len(_cbd_trips) > 0:
        _cbd_analysis = _cbd_trips.with_columns(
            (pl.col("cbd_congestion_fee") / pl.col("base_passenger_fare") * 100).alias(
                "fee_pct_of_fare"
            )
        )

        _by_distance = (
            _cbd_analysis.with_columns(
                pl.when(pl.col("trip_miles") < 2)
                .then(pl.lit("Short (<2 mi)"))
                .when(pl.col("trip_miles") < 5)
                .then(pl.lit("Medium (2-5 mi)"))
                .when(pl.col("trip_miles") < 10)
                .then(pl.lit("Long (5-10 mi)"))
                .otherwise(pl.lit("Very Long (10+ mi)"))
                .alias("distance_bucket")
            )
            .group_by("distance_bucket")
            .agg(
                [
                    pl.len().alias("trips"),
                    pl.col("fee_pct_of_fare").mean().alias("avg_fee_pct"),
                    pl.col("base_passenger_fare").mean().alias("avg_fare"),
                ]
            )
        )

        fig_fee = px.bar(
            _by_distance.to_pandas(),
            x="distance_bucket",
            y="avg_fee_pct",
            title="CBD Fee as % of Fare (by Trip Distance)",
            color="avg_fee_pct",
            color_continuous_scale="Reds",
            labels={"avg_fee_pct": "Fee % of Fare", "distance_bucket": "Trip Distance"},
        )
        fig_fee.update_layout(template="plotly_white", height=400)

        _output = mo.vstack(
            [
                mo.callout(
                    mo.md("""
    **Key Finding**: The $1.50 CBD congestion fee is **regressive** — 
    it represents a larger percentage of short trips than long trips.

    - Short trips (<2 mi): Fee is ~5-8% of fare
    - Long trips (10+ mi): Fee is <2% of fare
                """),
                    kind="info",
                ),
                mo.ui.plotly(fig_fee),
            ]
        )
    else:
        _output = mo.callout(mo.md("No CBD fee data available in current selection"), kind="warn")

    _output
    return


if __name__ == "__main__":
    app.run()
