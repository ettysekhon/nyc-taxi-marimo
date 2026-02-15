import polars as pl

HVFHS_COMPANIES: dict[str, str] = {
    "HV0002": "Juno",
    "HV0003": "Uber",
    "HV0004": "Via",
    "HV0005": "Lyft",
}

BASE_TO_HVFHS: dict[str, str] = {
    "B02914": "HV0002",
    "B02907": "HV0002",
    "B02908": "HV0002",
    "B03035": "HV0002",
    "B02510": "HV0005",
    "B02844": "HV0005",
    "B03136": "HV0004",
    "B02800": "HV0004",
    "B02877": "HV0003",
    "B02866": "HV0003",
    "B02882": "HV0003",
    "B02869": "HV0003",
    "B02617": "HV0003",
    "B02876": "HV0003",
    "B02865": "HV0003",
    "B02512": "HV0003",
    "B02888": "HV0003",
    "B02864": "HV0003",
    "B02883": "HV0003",
    "B02875": "HV0003",
    "B02682": "HV0003",
    "B02880": "HV0003",
    "B02870": "HV0003",
    "B02404": "HV0003",
    "B02598": "HV0003",
    "B02765": "HV0003",
    "B02879": "HV0003",
    "B02867": "HV0003",
    "B02878": "HV0003",
    "B02887": "HV0003",
    "B02872": "HV0003",
    "B02836": "HV0003",
    "B02884": "HV0003",
    "B02835": "HV0003",
    "B02764": "HV0003",
    "B02889": "HV0003",
    "B02871": "HV0003",
    "B02395": "HV0003",
}

COMPANY_COLORS: dict[str, str] = {
    "Yellow Taxi": "#F7B731",
    "Green Taxi": "#20BF6B",
    "Uber": "#000000",
    "Lyft": "#FF00BF",
    "Via": "#1A73E8",
    "Juno": "#6C5CE7",
    "Other FHV": "#95A5A6",
}


def get_company_name(hvfhs_license_num: str | None = None, base_num: str | None = None) -> str:
    """
    Get company name from HVFHS license number or base number.

    Args:
        hvfhs_license_num: High-volume license (e.g., 'HV0003')
        base_num: Base license number (e.g., 'B02617')

    Returns:
        Company name string, or 'Other FHV' if not identified
    """
    if hvfhs_license_num and hvfhs_license_num in HVFHS_COMPANIES:
        return HVFHS_COMPANIES[hvfhs_license_num]

    if base_num and base_num in BASE_TO_HVFHS:
        hvfhs = BASE_TO_HVFHS[base_num]
        return HVFHS_COMPANIES.get(hvfhs, "Other FHV")

    return "Other FHV"


def get_company_color(company_name: str) -> str:
    """
    Get brand colour for a company.

    Args:
        company_name: Company name (e.g., 'Uber', 'Yellow Taxi')

    Returns:
        Hex colour string
    """
    return COMPANY_COLORS.get(company_name, "#95A5A6")


def enrich_with_company(
    df: pl.DataFrame,
    hvfhs_col: str = "hvfhs_license_num",
    base_col: str = "dispatching_base_num",
) -> pl.DataFrame:
    """
    Add 'company' and 'company_color' columns to a dataframe.

    Args:
        df: Polars DataFrame with trip data
        hvfhs_col: Column name for HVFHS license number
        base_col: Column name for base license number

    Returns:
        DataFrame with added columns
    """
    has_hvfhs = hvfhs_col in df.columns
    has_base = base_col in df.columns

    if has_hvfhs:
        df = df.with_columns(
            pl.col(hvfhs_col).replace(HVFHS_COMPANIES).fill_null("Other FHV").alias("company")
        )
    elif has_base:
        base_to_company = {k: HVFHS_COMPANIES[v] for k, v in BASE_TO_HVFHS.items()}
        df = df.with_columns(
            pl.col(base_col).replace(base_to_company).fill_null("Other FHV").alias("company")
        )
    else:
        df = df.with_columns(pl.lit("Other FHV").alias("company"))

    df = df.with_columns(
        pl.col("company").replace(COMPANY_COLORS).fill_null("#95A5A6").alias("company_color")
    )

    return df
