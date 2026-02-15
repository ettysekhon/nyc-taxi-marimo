"""
NYC Taxi Marimo - Notebook 01: Marimo Fundamentals

The document links below provide more detailed information on the concepts covered in this notebook.

Documentation:
    - Marimo basics: https://docs.marimo.io/guides/reactivity/
    - UI elements: https://docs.marimo.io/api/inputs/
"""

import marimo

__generated_with = "0.19.5"
app = marimo.App(width="medium")


@app.cell
def _():
    from datetime import date

    import marimo as mo
    import plotly.express as px
    import polars as pl

    from utils.styling import TAXI_COLORS
    return TAXI_COLORS, date, mo, pl, px


@app.cell
def _(mo):
    mo.md("""
    # Marimo 101
    """)
    return


@app.cell
def _():
    firstName = "Etty"
    return (firstName,)


@app.cell
def _(firstName, mo):
    mo.md(f"""
    Welcome to Marimo **{firstName}**, here we can see how to interpolate 
    Python values into Markdown strings.
    """)
    return


@app.cell
def _():
    a = 10
    b = 30
    return a, b


@app.cell
def _(a, b, mo):
    c = a + b
    mo.md(f"""
    The value of c is **{c}** - changing a or b will trigger a re-execution.

    Check the dependency graph on the sidebar!
    """)
    return


@app.cell
def _(mo):
    slider = mo.ui.slider(start=0, stop=100, label="Select a value", value=50)
    slider
    return (slider,)


@app.cell
def _(mo, slider):
    _output_val = ""
    if slider.value < 30:
        _output_val = "Low"
    elif slider.value > 70:
        _output_val = "High"
    else:
        _output_val = "Medium"

    mo.md(f"The slider value is {_output_val}")
    return


@app.cell
def _(mo):
    dropdown = mo.ui.dropdown(
        options=["Yellow Taxi", "Green Taxi", "Uber", "Lyft", "Via"],
        value="Yellow Taxi",
        label="Select service type",
        searchable=True,
    )
    dropdown
    return (dropdown,)


@app.cell
def _(TAXI_COLORS, dropdown, mo):
    """Use imported TAXI_COLORS from utils.styling"""
    colour = TAXI_COLORS.get(dropdown.value, "#95A5A6")
    mo.md(f'Selected: <span style="color: {colour}; font-weight: bold;">{dropdown.value}</span>')
    return


@app.cell
def _(mo):
    text_input = mo.ui.text(placeholder="Enter text")
    checkbox = mo.ui.checkbox(label="Check me")
    date_picker = mo.ui.date()

    text_input, checkbox, date_picker
    return checkbox, date_picker, text_input


@app.cell
def _(checkbox, date_picker, mo, text_input):
    mo.md(f"""
    **Input selections:**

    - Text: {text_input.value}
    - Checkbox: {checkbox.value}
    - Date: {date_picker.value}
    """)
    return


@app.cell
def _(mo):
    items, set_items = mo.state([])

    item_input = mo.ui.text(placeholder="Enter an item")

    add_button = mo.ui.button(
        label="Add",
        on_change=lambda _: set_items(
            lambda lst: lst + [item_input.value] if item_input.value else lst
        ),
    )

    clear_button = mo.ui.button(
        label="Clear",
        on_change=lambda _: set_items([]),
    )

    mo.hstack([item_input, add_button, clear_button])
    return (items,)


@app.cell
def _(items, mo):
    mo.md(f"""
    **Items:** {items()}
    """)
    return


@app.cell
def _(mo):
    def _():
        slider = mo.ui.slider(start=0, stop=100, label="Value")
        dropdown = mo.ui.dropdown(options=["A", "B", "C"])
        button = mo.ui.button(label="Click")
        return mo.hstack([slider, dropdown, button])

    _()
    return


@app.cell
def _(mo):
    def _():
        return mo.vstack(
            [
                mo.md("**Name**"),
                mo.ui.text(placeholder="Enter your name"),
                mo.md("**Date of Birth**"),
                mo.ui.date(),
                mo.md("**Subscribe?**"),
                mo.ui.checkbox(label="Yes, send me updates"),
            ],
            gap=0.5,
        )

    _()
    return


@app.cell
def _(mo):
    form = mo.ui.dictionary(
        {
            "name": mo.ui.text(placeholder="Enter your name"),
            "dob": mo.ui.date(),
            "subscribe": mo.ui.checkbox(label="Send me updates"),
        }
    )

    mo.vstack(
        [
            mo.md("**Name**"),
            form["name"],
            mo.md("**Date of Birth**"),
            form["dob"],
            mo.md("**Subscribe?**"),
            form["subscribe"],
        ],
        gap=0.5,
    )
    return (form,)


@app.cell
def _(form):
    print(f"Form value {form.value}")
    return


@app.cell
def _(mo):
    def _():
        return mo.vstack(
            [
                mo.hstack(
                    [
                        mo.ui.slider(start=0, stop=100, label="A"),
                        mo.ui.slider(start=0, stop=100, label="B"),
                    ]
                ),
                mo.hstack(
                    [
                        mo.ui.checkbox(label="Option 1"),
                        mo.ui.checkbox(label="Option 2"),
                    ]
                ),
            ],
            gap=1,
        )

    _()
    return


@app.cell
def _(mo):
    congestion_charge_form = mo.ui.dictionary(
        {
            "trip_type": mo.ui.dropdown(
                options=["Yellow Taxi", "Green Taxi", "Uber", "Lyft"], value="Yellow Taxi"
            ),
            "cbd_applicable": mo.ui.checkbox(label="Trip enters Congestion Relief Zone?"),
            "time_of_day": mo.ui.dropdown(
                options=["Peak (5am-9pm)", "Overnight"], value="Peak (5am-9pm)"
            ),
            "distance_miles": mo.ui.number(start=0.1, stop=50, step=0.1, value=2.0),
        }
    )
    return (congestion_charge_form,)


@app.cell
def _(congestion_charge_form, mo):
    base_fields = mo.vstack(
        [
            mo.md("**Trip Type**"),
            congestion_charge_form["trip_type"],
            mo.md("**Distance (miles)**"),
            congestion_charge_form["distance_miles"],
            mo.md("---"),
            congestion_charge_form["cbd_applicable"],
        ],
        gap=0.5,
    )

    if congestion_charge_form.value["cbd_applicable"]:
        output = mo.vstack(
            [
                base_fields,
                mo.callout(
                    mo.vstack(
                        [
                            mo.md("**Congestion Zone Details**"),
                            mo.md("Time of entry:"),
                            congestion_charge_form["time_of_day"],
                        ],
                        gap=0.5,
                    ),
                    kind="info",
                ),
            ],
            gap=1,
        )
    else:
        output = base_fields

    output
    return


@app.cell
def _(congestion_charge_form, mo):
    CBD_FEES = {"Yellow Taxi": 0.75, "Green Taxi": 0.75, "Uber": 1.50, "Lyft": 1.50}
    fee = (
        CBD_FEES[congestion_charge_form.value["trip_type"]]
        if congestion_charge_form.value["cbd_applicable"]
        else 0
    )

    mo.callout(
        mo.md(f"**CBD Congestion Fee: ${fee:.2f}**"),
        kind="success" if fee == 0 else "warn",
    )
    return


@app.cell
def _(mo):
    trip_inputs = mo.ui.dictionary(
        {
            "distance_miles": mo.ui.number(
                start=0.5, stop=50, step=0.5, value=3.0, label="Distance (miles)"
            ),
            "time_minutes": mo.ui.number(
                start=1, stop=120, step=1, value=15, label="Trip time (minutes)"
            ),
            "enters_cbd": mo.ui.checkbox(label="Enters Congestion Relief Zone"),
            "taxi_type": mo.ui.dropdown(options=["Yellow Taxi", "Green Taxi"], value="Yellow Taxi"),
            "rideshare_company": mo.ui.dropdown(options=["Uber", "Lyft"], value="Uber"),
            "shared_ride": mo.ui.checkbox(label="Shared/Pool ride"),
            "surge_multiplier": mo.ui.slider(
                start=1.0, stop=3.0, step=0.1, value=1.0, label="Surge multiplier"
            ),
        }
    )
    return (trip_inputs,)


@app.cell
def _(mo, trip_inputs):
    tabs = mo.ui.tabs(
        {
            "Taxi": mo.vstack(
                [
                    mo.md("### Yellow/Green Taxi Fare"),
                    trip_inputs["taxi_type"],
                    trip_inputs["distance_miles"],
                    trip_inputs["time_minutes"],
                    trip_inputs["enters_cbd"],
                    mo.md("*NYC taxi rates: $3.00 base + $2.50/mile + $0.50/min*"),
                ],
                gap=0.5,
            ),
            "Rideshare": mo.vstack(
                [
                    mo.md("### Uber/Lyft Fare"),
                    trip_inputs["rideshare_company"],
                    trip_inputs["distance_miles"],
                    trip_inputs["time_minutes"],
                    trip_inputs["enters_cbd"],
                    trip_inputs["shared_ride"],
                    trip_inputs["surge_multiplier"],
                ],
                gap=0.5,
            ),
            "Compare": mo.md("*See summary below*"),
        }
    )

    tabs
    return


@app.cell
def _(mo, trip_inputs):
    distance = trip_inputs.value["distance_miles"]
    time_mins = trip_inputs.value["time_minutes"]
    cbd = trip_inputs.value["enters_cbd"]
    surge = trip_inputs.value["surge_multiplier"]
    shared = trip_inputs.value["shared_ride"]

    taxi_base = 3.00
    taxi_per_mile = 2.50
    taxi_per_min = 0.50
    taxi_cbd_fee = 0.75 if cbd else 0
    taxi_fare = taxi_base + (distance * taxi_per_mile) + (time_mins * taxi_per_min) + taxi_cbd_fee

    rideshare_base = 2.50
    rideshare_per_mile = 1.75
    rideshare_per_min = 0.35
    rideshare_cbd_fee = 1.50 if cbd else 0
    rideshare_fare = (
        rideshare_base + (distance * rideshare_per_mile) + (time_mins * rideshare_per_min)
    ) * surge
    rideshare_fare = rideshare_fare * 0.7 if shared else rideshare_fare
    rideshare_fare += rideshare_cbd_fee

    cheaper = "Taxi" if taxi_fare < rideshare_fare else "Rideshare"
    savings = abs(taxi_fare - rideshare_fare)

    mo.hstack(
        [
            mo.callout(
                mo.md(f"""
            **{trip_inputs.value["taxi_type"]}**

            Base fare: $3.00  
            Distance ({distance} mi): ${distance * taxi_per_mile:.2f}  
            Time ({time_mins} min): ${time_mins * taxi_per_min:.2f}  
            CBD fee: ${taxi_cbd_fee:.2f}

            **Total: ${taxi_fare:.2f}**
        """),
                kind="neutral",
            ),
            mo.callout(
                mo.md(f"""
            **{trip_inputs.value["rideshare_company"]}**

            Base fare: $2.50  
            Distance ({distance} mi): ${distance * rideshare_per_mile:.2f}  
            Time ({time_mins} min): ${time_mins * rideshare_per_min:.2f}  
            Surge ({surge}x): applied  
            {"Pool discount: -30%" if shared else ""}
            CBD fee: ${rideshare_cbd_fee:.2f}

            **Total: ${rideshare_fare:.2f}**
        """),
                kind="neutral",
            ),
            mo.callout(
                mo.md(f"""
            **Winner**

            {cheaper} is cheaper  
            by **${savings:.2f}**
        """),
                kind="success",
            ),
        ],
        gap=1,
    )
    return


@app.cell
def _(date, pl):
    sample_trips = pl.DataFrame(
        {
            "date": [
                date(2025, 1, 5),
                date(2025, 1, 5),
                date(2025, 1, 6),
                date(2025, 1, 6),
                date(2025, 1, 7),
            ],
            "trip_type": ["Yellow Taxi", "Uber", "Yellow Taxi", "Lyft", "Green Taxi"],
            "distance_miles": [2.3, 5.1, 1.8, 3.2, 4.5],
            "fare": [12.50, 18.75, 9.25, 14.00, 16.50],
            "cbd_fee": [0.75, 1.50, 0.75, 1.50, 0.00],
        }
    )

    sample_trips
    return (sample_trips,)


@app.cell
def _(mo):
    """Filter slider - defined in separate cell."""
    fare_filter = mo.ui.slider(start=0, stop=20, step=0.5, value=10, label="Minimum fare ($)")
    fare_filter
    return (fare_filter,)


@app.cell
def _(fare_filter, mo, pl, sample_trips):
    """Filtered DataFrame display - reads fare_filter.value."""
    filtered_trips = sample_trips.filter(pl.col("fare") >= fare_filter.value)

    mo.vstack(
        [
            mo.md(f"**Showing {len(filtered_trips)} trips with fare ≥ ${fare_filter.value:.2f}**"),
            filtered_trips,
        ]
    )
    return


@app.cell
def _(TAXI_COLORS, px, sample_trips):
    """Bar chart using imported TAXI_COLORS."""
    fig = px.bar(
        sample_trips.to_pandas(),
        x="trip_type",
        y="fare",
        color="trip_type",
        color_discrete_map=TAXI_COLORS,
        title="Fares by Trip Type",
    )
    fig
    return


@app.cell
def _(mo):
    """Column selector for dynamic chart."""
    y_column = mo.ui.dropdown(
        options=["fare", "distance_miles", "cbd_fee"],
        value="fare",
        label="Select metric to plot",
    )
    y_column
    return (y_column,)


@app.cell
def _(TAXI_COLORS, px, sample_trips, y_column):
    """Dynamic chart based on column selection."""
    fig_dynamic = px.bar(
        sample_trips.to_pandas(),
        x="trip_type",
        y=y_column.value,
        color="trip_type",
        color_discrete_map=TAXI_COLORS,
        title=f"{y_column.value.replace('_', ' ').title()} by Trip Type",
    )
    fig_dynamic
    return


@app.cell
def _(mo):
    mo.md("""
    ## What I Learned

    ### The Split Cell Pattern

    The most important lesson: **define UI elements in one cell, read `.value` in another**.

    Marimo won't let you access `.value` in the same cell that creates the element.

    ### `mo.ui.dictionary()` is the Answer

    When I wanted to avoid polluting the global namespace with lots of variables:
    ```python
    # Cell 1: define
    form = mo.ui.dictionary({
    "name": mo.ui.text(),
    "age": mo.ui.number(start=0, stop=120),
    })
    form  # display it

    # Cell 2: read values
    form.value["name"]
    form.value["age"]
    ```

    One global variable, multiple named inputs, fully reactive.

    ### `def _(): ... _()` for Display-Only

    When I don't need to access values elsewhere:
    ```python
    def _():
    slider = mo.ui.slider(start=0, stop=100)
    return mo.hstack([slider, mo.md("Demo")])
    _()
    ```

    But the trade-off: those variables don't exist outside the function.

    ### Import from Utils

    Instead of defining `TAXI_COLORS` everywhere:
    ```python
    from utils.styling import TAXI_COLORS
    ```

    ### Gotchas I Hit

    - `if/else` doesn't display anything - need to assign to a variable and put it as the last line
    - A cell doesn't re-run itself when its own state changes
    - Importing the same module in multiple cells causes a redefinition error

    ### The EDA Pattern

    For data exploration, it's always:
    1. **Cell A**: UI element (filter/selector)
    2. **Cell B**: Filter data + display chart/table

    Change the UI, cell B re-runs. Simple.
    """)
    return


if __name__ == "__main__":
    app.run()
