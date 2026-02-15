# NYC Taxi Data Sources

This directory contains data files and documentation for the NYC Taxi Marimo project.

## Directory Structure

```
data/
├── README.md           # This file
├── docs/               # Data dictionaries and documentation (PDFs)
├── maps/               # Borough zone maps for reference
├── raw/                # Downloaded raw data (gitignored)
├── processed/          # Processed/cached data (gitignored)
└── taxi_zone_lookup.csv # Zone ID to name/borough mapping
```

## Data Sources

### Trip Record Data (Parquet)

TLC trip data is available from the NYC Taxi & Limousine Commission:
- **Base URL**: `https://d37ci6vzurychx.cloudfront.net/trip-data/`
- **Format**: Apache Parquet (columnar, compressed)
- **Update frequency**: ~2 months lag (Jan-Jun available by August, Jul-Dec by February)

#### URL Patterns

| Trip Type | URL Pattern | Data Start |
|-----------|-------------|------------|
| Yellow Taxi | `yellow_tripdata_YYYY-MM.parquet` | 2009-01 |
| Green Taxi | `green_tripdata_YYYY-MM.parquet` | 2013-08 |
| FHV | `fhv_tripdata_YYYY-MM.parquet` | 2015-01 |
| HVFHS (Uber/Lyft) | `fhvhv_tripdata_YYYY-MM.parquet` | 2019-02 |

#### Example URLs (January 2025)

```
https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2025-01.parquet
https://d37ci6vzurychx.cloudfront.net/trip-data/green_tripdata_2025-01.parquet
https://d37ci6vzurychx.cloudfront.net/trip-data/fhv_tripdata_2025-01.parquet
https://d37ci6vzurychx.cloudfront.net/trip-data/fhvhv_tripdata_2025-01.parquet
```

### Zone Reference Data

| File | URL | Description |
|------|-----|-------------|
| Zone Lookup (CSV) | https://s3.amazonaws.com/nyc-tlc/misc/taxi+_zone_lookup.csv | Zone ID → Borough, Name, Service Zone |
| Zone Shapefile (ZIP) | https://s3.amazonaws.com/nyc-tlc/misc/taxi_zones.zip | Geographic boundaries (263 zones) |

### Downloading Data

**Option 1: Direct query with DuckDB (recommended)**

No download needed! DuckDB can query Parquet files directly from URLs:

```python
import duckdb
conn = duckdb.connect()
df = conn.execute("""
    SELECT * FROM read_parquet(
        'https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2025-01.parquet'
    ) LIMIT 1000
""").pl()
```

**Option 2: Download for local analysis**

```bash
# Download a single file
curl -O https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2025-01.parquet

# Download zone lookup
curl -o taxi_zone_lookup.csv "https://s3.amazonaws.com/nyc-tlc/misc/taxi+_zone_lookup.csv"

# Download and extract shapefile
curl -O https://s3.amazonaws.com/nyc-tlc/misc/taxi_zones.zip
unzip taxi_zones.zip -d taxi_zones/
```

**Option 3: Use the Makefile**

```bash
make download-zones    # Download zone reference data
make download-sample   # Download Jan 2025 sample data
```

## Data Size Reference

Approximate sizes per month (compressed Parquet):

| Trip Type | Rows/Month | File Size |
|-----------|------------|-----------|
| Yellow Taxi | 3-4 million | ~50-70 MB |
| Green Taxi | 80-100K | ~2-4 MB |
| FHV | 1-2 million | ~30-50 MB |
| HVFHS | 20-25 million | ~400-600 MB |

## Key Fields

### Congestion Pricing (NEW - Jan 2025)

The `cbd_congestion_fee` field captures the MTA Congestion Relief Zone charge:
- **Effective date**: January 5, 2025
- **Applies to**: Trips entering Manhattan below 60th Street
- **Amount**: Varies by vehicle type and time of day ($0.75-$2.50 for taxis)

### HVFHS Company Identification

| License Number | Company |
|----------------|---------|
| HV0002 | Juno (defunct) |
| HV0003 | Uber |
| HV0004 | Via |
| HV0005 | Lyft |

## Documentation

The `docs/` subdirectory should contain:
- Yellow Taxi Data Dictionary (PDF)
- Green Taxi Data Dictionary (PDF)
- FHV Data Dictionary (PDF)
- HVFHS Data Dictionary (PDF)
- TLC Trip Record User Guide (PDF)

Download from: https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page

## Notes

- **Privacy**: No exact coordinates are provided; only zone IDs
- **Timestamps**: All times are in New York local time (EST/EDT)
- **Currency**: All amounts are in USD
- **Missing values**: NULL typically means "not applicable" or "not recorded"
