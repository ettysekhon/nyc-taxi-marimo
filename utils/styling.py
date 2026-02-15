TAXI_COLORS: dict[str, str] = {
    "Yellow Taxi": "#F7B731",
    "Green Taxi": "#20BF6B",
    "Uber": "#000000",
    "Lyft": "#FF00BF",
    "Via": "#1A73E8",
    "Juno": "#6C5CE7",
    "Other FHV": "#95A5A6",
}

BOROUGH_COLORS: dict[str, str] = {
    "Manhattan": "#E74C3C",
    "Brooklyn": "#3498DB",
    "Queens": "#F39C12",
    "Bronx": "#27AE60",
    "Staten Island": "#9B59B6",
    "EWR": "#95A5A6",
}

TIME_COLORS: dict[str, str] = {
    "rush_hour": "#E74C3C",
    "off_peak": "#3498DB",
    "overnight": "#2C3E50",
    "weekend": "#9B59B6",
}

CONGESTION_COLORS: dict[str, str] = {
    "pre_congestion": "#3498DB",
    "post_congestion": "#E74C3C",
    "cbd_zone": "#E74C3C",
    "non_cbd": "#95A5A6",
}

SEQUENTIAL_SCALE = [
    "#F7F7F7",
    "#D9F0D3",
    "#A6DBA0",
    "#5AAE61",
    "#1B7837",
    "#00441B",
]

DIVERGING_SCALE = [
    "#D73027",
    "#FC8D59",
    "#FEE08B",
    "#FFFFBF",
    "#D9EF8B",
    "#91CF60",
    "#1A9850",
]


def create_plotly_theme() -> dict:
    """
    Create a Plotly template for consistent styling.

    Returns:
        Dict that can be passed to plotly.io.templates

    Usage:
        >>> import plotly.io as pio
        >>> pio.templates["nyc_taxi"] = create_plotly_theme()
        >>> pio.templates.default = "nyc_taxi"
    """
    return {
        "layout": {
            "font": {"family": "Inter, -apple-system, BlinkMacSystemFont, sans-serif", "size": 12},
            "paper_bgcolor": "white",
            "plot_bgcolor": "white",
            "margin": {"l": 60, "r": 30, "t": 60, "b": 60},
            "colorway": list(TAXI_COLORS.values()),
            "hovermode": "x unified",
            "legend": {
                "orientation": "h",
                "yanchor": "bottom",
                "y": 1.02,
                "xanchor": "right",
                "x": 1,
            },
            "xaxis": {
                "showgrid": True,
                "gridwidth": 1,
                "gridcolor": "#E5E5E5",
                "showline": True,
                "linewidth": 1,
                "linecolor": "#CCCCCC",
            },
            "yaxis": {
                "showgrid": True,
                "gridwidth": 1,
                "gridcolor": "#E5E5E5",
                "showline": True,
                "linewidth": 1,
                "linecolor": "#CCCCCC",
            },
        }
    }


def create_altair_theme() -> dict:
    """
    Create an Altair theme for consistent styling.

    Returns:
        Dict that can be registered with altair.themes.register

    Usage:
        >>> import altair as alt
        >>> alt.themes.register("nyc_taxi", lambda: create_altair_theme())
        >>> alt.themes.enable("nyc_taxi")
    """
    return {
        "config": {
            "view": {"strokeWidth": 0},
            "axis": {
                "labelFontSize": 11,
                "titleFontSize": 12,
                "titleFontWeight": "normal",
                "gridColor": "#E5E5E5",
                "domainColor": "#CCCCCC",
            },
            "legend": {
                "labelFontSize": 11,
                "titleFontSize": 12,
            },
            "title": {
                "fontSize": 14,
                "fontWeight": "bold",
            },
            "range": {
                "category": list(TAXI_COLORS.values()),
            },
        }
    }


def get_color_for_trip_type(trip_type: str) -> str:
    """
    Get colour for a trip type string.

    Args:
        trip_type: 'yellow', 'green', 'fhv', 'fhvhv', or company name

    Returns:
        Hex colour string
    """
    mapping = {
        "yellow": "Yellow Taxi",
        "green": "Green Taxi",
        "fhv": "Other FHV",
        "fhvhv": "Uber",
        "uber": "Uber",
        "lyft": "Lyft",
        "via": "Via",
        "juno": "Juno",
    }

    key = trip_type.lower().strip()
    full_name = mapping.get(key, trip_type)

    return TAXI_COLORS.get(full_name, "#95A5A6")


def create_borough_colormap() -> dict:
    """
    Create a colour mapping suitable for GeoPandas/Folium choropleth.

    Returns:
        Dict mapping borough names to colours
    """
    return BOROUGH_COLORS.copy()


def format_currency(value: float, currency: str = "$") -> str:
    """
    Format a number as currency for display in plots.

    Args:
        value: Numeric value
        currency: Currency symbol (default '$')

    Returns:
        Formatted string like '$12.50'
    """
    if value < 0:
        return f"-{currency}{abs(value):.2f}"
    return f"{currency}{value:.2f}"


def format_large_number(value: int | float) -> str:
    """
    Format large numbers with K/M/B suffixes.

    Args:
        value: Numeric value

    Returns:
        Formatted string like '1.2M' or '450K'
    """
    abs_value = abs(value)
    sign = "-" if value < 0 else ""

    if abs_value >= 1_000_000_000:
        return f"{sign}{abs_value / 1_000_000_000:.1f}B"
    elif abs_value >= 1_000_000:
        return f"{sign}{abs_value / 1_000_000:.1f}M"
    elif abs_value >= 1_000:
        return f"{sign}{abs_value / 1_000:.1f}K"
    else:
        return f"{sign}{abs_value:.0f}"


def get_congestion_color(is_post_congestion: bool) -> str:
    """
    Get colour for congestion pricing comparison.

    Args:
        is_post_congestion: True for after Jan 5, 2025

    Returns:
        Hex colour string
    """
    return CONGESTION_COLORS["post_congestion" if is_post_congestion else "pre_congestion"]
