from datetime import date

BASE_URL = "https://d37ci6vzurychx.cloudfront.net/trip-data"

TRIP_TYPES: dict[str, str] = {
    "yellow": "yellow_tripdata",
    "green": "green_tripdata",
    "fhv": "fhv_tripdata",
    "fhvhv": "fhvhv_tripdata",
}

DATA_AVAILABILITY: dict[str, dict[str, tuple[int, int]]] = {
    "yellow": {"start": (2009, 1), "end": (2025, 11)},
    "green": {"start": (2013, 8), "end": (2025, 11)},
    "fhv": {"start": (2015, 1), "end": (2025, 11)},
    "fhvhv": {"start": (2019, 2), "end": (2025, 11)},
}

CONGESTION_PRICING_START = date(2025, 1, 5)


def build_trip_url(trip_type: str, year: int, month: int) -> str:
    """
    Build the URL for a specific trip data file.

    Args:
        trip_type: One of 'yellow', 'green', 'fhv', 'fhvhv'
        year: Year (e.g., 2025)
        month: Month (1-12)

    Returns:
        Full URL to the Parquet file

    Raises:
        ValueError: If trip_type is invalid
    """
    if trip_type not in TRIP_TYPES:
        raise ValueError(
            f"Invalid trip_type '{trip_type}'. Must be one of: {list(TRIP_TYPES.keys())}"
        )

    prefix = TRIP_TYPES[trip_type]
    return f"{BASE_URL}/{prefix}_{year}-{month:02d}.parquet"


def get_available_months(trip_type: str) -> list[tuple[int, int]]:
    """
    Get all available (year, month) tuples for a trip type.

    Args:
        trip_type: One of 'yellow', 'green', 'fhv', 'fhvhv'

    Returns:
        List of (year, month) tuples in chronological order
    """
    if trip_type not in DATA_AVAILABILITY:
        raise ValueError(f"Invalid trip_type '{trip_type}'")

    start_year, start_month = DATA_AVAILABILITY[trip_type]["start"]
    end_year, end_month = DATA_AVAILABILITY[trip_type]["end"]

    months = []
    year, month = start_year, start_month

    while (year, month) <= (end_year, end_month):
        months.append((year, month))
        month += 1
        if month > 12:
            month = 1
            year += 1

    return months


def build_urls_for_range(
    trip_type: str,
    start_year: int,
    start_month: int,
    end_year: int,
    end_month: int,
) -> list[str]:
    """
    Build URLs for a range of months.

    Args:
        trip_type: One of 'yellow', 'green', 'fhv', 'fhvhv'
        start_year, start_month: Start of range
        end_year, end_month: End of range (inclusive)

    Returns:
        List of URLs in chronological order
    """
    urls = []
    year, month = start_year, start_month

    while (year, month) <= (end_year, end_month):
        urls.append(build_trip_url(trip_type, year, month))
        month += 1
        if month > 12:
            month = 1
            year += 1

    return urls


def get_congestion_pricing_months() -> list[tuple[int, int]]:
    """
    Get months with congestion pricing data (Jan 2025 onwards).

    Returns:
        List of (year, month) tuples from Jan 2025 to latest available
    """
    # Use yellow taxi as reference for latest available
    end_year, end_month = DATA_AVAILABILITY["yellow"]["end"]

    months = []
    year, month = 2025, 1

    while (year, month) <= (end_year, end_month):
        months.append((year, month))
        month += 1
        if month > 12:
            month = 1
            year += 1

    return months


def get_pre_congestion_comparison_months(n_months: int = 12) -> list[tuple[int, int]]:
    """
    Get months before congestion pricing for comparison analysis.

    Args:
        n_months: Number of months to retrieve (default 12)

    Returns:
        List of (year, month) tuples ending in Dec 2024
    """
    months = []

    # Work backwards from Dec 2024
    year, month = 2024, 12

    for _ in range(n_months):
        months.append((year, month))
        month -= 1
        if month < 1:
            month = 12
            year -= 1

    # Return in chronological order
    return list(reversed(months))


def is_congestion_pricing_active(year: int, month: int, day: int = 1) -> bool:
    """
    Check if congestion pricing was active on a given date.

    Args:
        year: Year
        month: Month (1-12)
        day: Day of month (default 1)

    Returns:
        True if date is on or after Jan 5, 2025
    """
    check_date = date(year, month, day)
    return check_date >= CONGESTION_PRICING_START
