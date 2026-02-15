from functools import lru_cache
from pathlib import Path

import polars as pl

AIRPORT_ZONES: dict[str, int] = {
    "JFK": 132,
    "LaGuardia": 138,
    "Newark": 1,
}

MANHATTAN_CBD_ZONES: list[int] = [
    4,
    12,
    13,
    45,
    48,
    50,
    68,
    79,
    87,
    88,
    90,
    100,
    107,
    113,
    114,
    125,
    137,
    140,
    141,
    142,
    143,
    144,
    148,
    151,
    158,
    161,
    162,
    163,
    164,
    170,
    186,
    209,
    211,
    224,
    229,
    230,
    231,
    232,
    233,
    234,
    237,
    238,
    239,
    246,
    249,
    261,
    262,
    263,
]

BOROUGHS: list[str] = ["Manhattan", "Bronx", "Brooklyn", "Queens", "Staten Island", "EWR"]


@lru_cache(maxsize=1)
def load_zone_lookup(filepath: str | Path = "data/taxi_zone_lookup.csv") -> pl.DataFrame:
    """
    Load the taxi zone lookup table.

    Args:
        filepath: Path to taxi_zone_lookup.csv

    Returns:
        DataFrame with columns: LocationID, Borough, Zone, service_zone
    """
    df = pl.read_csv(filepath)

    if "LocationID" in df.columns:
        df = df.with_columns(pl.col("LocationID").cast(pl.Int32))

    return df


def get_zone_name(zones_df: pl.DataFrame, location_id: int) -> str:
    """
    Get the zone name for a location ID.

    Args:
        zones_df: DataFrame from load_zone_lookup()
        location_id: TLC zone ID (1-263)

    Returns:
        Zone name string, or 'Unknown' if not found
    """
    result = zones_df.filter(pl.col("LocationID") == location_id)

    if len(result) == 0:
        return "Unknown"

    return result["Zone"][0]


def get_borough(zones_df: pl.DataFrame, location_id: int) -> str:
    """
    Get the borough for a location ID.

    Args:
        zones_df: DataFrame from load_zone_lookup()
        location_id: TLC zone ID (1-263)

    Returns:
        Borough name string, or 'Unknown' if not found
    """
    result = zones_df.filter(pl.col("LocationID") == location_id)

    if len(result) == 0:
        return "Unknown"

    return result["Borough"][0]


def get_service_zone(zones_df: pl.DataFrame, location_id: int) -> str:
    """
    Get the service zone type for a location ID.

    Args:
        zones_df: DataFrame from load_zone_lookup()
        location_id: TLC zone ID (1-263)

    Returns:
        Service zone string (e.g., 'Yellow Zone', 'Boro Zone')
    """
    result = zones_df.filter(pl.col("LocationID") == location_id)

    if len(result) == 0:
        return "Unknown"

    return result["service_zone"][0]


def is_cbd_zone(location_id: int) -> bool:
    """
    Check if a zone is within the Manhattan Congestion Relief Zone.

    The CBD (Central Business District) congestion pricing zone covers
    Manhattan below 60th Street, effective January 5, 2025.

    Args:
        location_id: TLC zone ID

    Returns:
        True if zone is in the CBD
    """
    return location_id in MANHATTAN_CBD_ZONES


def is_airport_zone(location_id: int) -> bool:
    """
    Check if a zone is an airport.

    Args:
        location_id: TLC zone ID

    Returns:
        True if zone is JFK, LaGuardia, or Newark
    """
    return location_id in AIRPORT_ZONES.values()


def get_airport_name(location_id: int) -> str | None:
    """
    Get airport name for a zone ID.

    Args:
        location_id: TLC zone ID

    Returns:
        Airport name or None if not an airport
    """
    for name, zone_id in AIRPORT_ZONES.items():
        if zone_id == location_id:
            return name
    return None


def enrich_with_zones(
    df: pl.DataFrame,
    zones_df: pl.DataFrame,
    pu_col: str = "PULocationID",
    do_col: str = "DOLocationID",
) -> pl.DataFrame:
    """
    Add zone names and borough columns to a trip dataframe.

    Args:
        df: Trip DataFrame
        zones_df: Zone lookup DataFrame
        pu_col: Pickup location column name
        do_col: Dropoff location column name

    Returns:
        DataFrame with added columns:
            - pu_zone, pu_borough, pu_service_zone
            - do_zone, do_borough, do_service_zone
            - is_cbd_trip (True if either PU or DO is in CBD)
    """
    zones_for_pu = zones_df.select(
        [
            pl.col("LocationID").alias(pu_col),
            pl.col("Zone").alias("pu_zone"),
            pl.col("Borough").alias("pu_borough"),
            pl.col("service_zone").alias("pu_service_zone"),
        ]
    )

    zones_for_do = zones_df.select(
        [
            pl.col("LocationID").alias(do_col),
            pl.col("Zone").alias("do_zone"),
            pl.col("Borough").alias("do_borough"),
            pl.col("service_zone").alias("do_service_zone"),
        ]
    )

    df = df.join(zones_for_pu, on=pu_col, how="left")

    df = df.join(zones_for_do, on=do_col, how="left")

    cbd_zones_set = set(MANHATTAN_CBD_ZONES)
    df = df.with_columns(
        (pl.col(pu_col).is_in(cbd_zones_set) | pl.col(do_col).is_in(cbd_zones_set)).alias(
            "is_cbd_trip"
        )
    )

    return df


def get_zones_by_borough(zones_df: pl.DataFrame, borough: str) -> list[int]:
    """
    Get all zone IDs for a specific borough.

    Args:
        zones_df: Zone lookup DataFrame
        borough: Borough name (e.g., 'Manhattan')

    Returns:
        List of zone IDs
    """
    result = zones_df.filter(pl.col("Borough") == borough)
    return result["LocationID"].to_list()


def get_zones_by_service_zone(zones_df: pl.DataFrame, service_zone: str) -> list[int]:
    """
    Get all zone IDs for a specific service zone type.

    Args:
        zones_df: Zone lookup DataFrame
        service_zone: Service zone type (e.g., 'Yellow Zone', 'Boro Zone')

    Returns:
        List of zone IDs
    """
    result = zones_df.filter(pl.col("service_zone") == service_zone)
    return result["LocationID"].to_list()
