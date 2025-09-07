# Real Incident Data Sources

## NYC Motor Vehicle Collisions Dataset

The NYC Open Data portal provides comprehensive motor vehicle collision data through the "Motor Vehicle Collisions - Crashes" dataset.

### Dataset Information

- **Dataset ID**: h9gi-nx95
- **Source**: NYC Open Data Portal
- **Update Frequency**: Daily
- **Data Range**: 2012-present
- **Total Records**: 1M+ collisions

### Access Methods

#### 1. Direct CSV Download

**URL**: https://data.cityofnewyork.us/api/views/h9gi-nx95/rows.csv?accessType=DOWNLOAD

```bash
# Download the full dataset
curl -o "Motor_Vehicle_Collisions_-_Crashes.csv" "https://data.cityofnewyork.us/api/views/h9gi-nx95/rows.csv?accessType=DOWNLOAD"
```

#### 2. SODA API (Near Real-Time)

**Base URL**: https://data.cityofnewyork.us/resource/h9gi-nx95.json

**Example Queries**:
```bash
# Get latest 200 collisions
curl "https://data.cityofnewyork.us/resource/h9gi-nx95.json?$limit=200&$order=crash_date%20DESC"

# Get collisions in specific date range
curl "https://data.cityofnewyork.us/resource/h9gi-nx95.json?$where=crash_date between '2024-01-01T00:00:00' and '2024-01-31T23:59:59'"

# Get collisions with injuries
curl "https://data.cityofnewyork.us/resource/h9gi-nx95.json?$where=number_of_persons_injured > 0"
```

### Key Data Fields

The dataset includes the following key columns used by the incidents loader:

#### Temporal Fields
- `CRASH DATE`: Date of collision (MM/DD/YYYY)
- `CRASH TIME`: Time of collision (HH:MM)

#### Location Fields
- `LATITUDE`: GPS latitude coordinate
- `LONGITUDE`: GPS longitude coordinate
- `ON STREET NAME`: Primary street name
- `CROSS STREET NAME`: Intersecting street name
- `BOROUGH`: NYC borough
- `ZIP CODE`: Postal code

#### Collision Details
- `CONTRIBUTING FACTOR VEHICLE 1`: Primary contributing factor
- `CONTRIBUTING FACTOR VEHICLE 2`: Secondary contributing factor
- `VEHICLE TYPE CODE 1`: Type of first vehicle
- `VEHICLE TYPE CODE 2`: Type of second vehicle

#### Injury/Fatality Data
- `NUMBER OF PERSONS INJURED`: Count of injured persons
- `NUMBER OF PERSONS KILLED`: Count of fatalities
- `NUMBER OF PEDESTRIANS INJURED`: Injured pedestrians
- `NUMBER OF PEDESTRIANS KILLED`: Fatal pedestrians
- `NUMBER OF CYCLIST INJURED`: Injured cyclists
- `NUMBER OF CYCLIST KILLED`: Fatal cyclists

#### Metadata
- `COLLISION_ID`: Unique identifier
- `UNIQUE KEY`: System-generated unique key

### Data Processing

The incidents loader processes this data as follows:

1. **Date/Time Parsing**: Combines `CRASH DATE` and `CRASH TIME` into UTC timestamp
2. **Location Validation**: Filters out records with invalid lat/lon coordinates
3. **Severity Classification**: 
   - "injury" if `NUMBER OF PERSONS INJURED > 0`
   - "other" for property damage only
4. **Type Classification**: Uses `CONTRIBUTING FACTOR VEHICLE 1` as incident type
5. **Text Description**: Combines street names for location context

### Sample Data

```csv
CRASH DATE,CRASH TIME,LATITUDE,LONGITUDE,ON STREET NAME,CROSS STREET NAME,CONTRIBUTING FACTOR VEHICLE 1,NUMBER OF PERSONS INJURED,NUMBER OF PERSONS KILLED
01/15/2024,14:30,40.7589,-73.9851,BROADWAY,W 42 ST,Driver Inattention/Distraction,2,0
01/15/2024,16:45,40.7505,-73.9934,7 AVE,W 34 ST,Following Too Closely,0,0
01/15/2024,18:20,40.7614,-73.9776,5 AVE,E 59 ST,Unsafe Speed,1,0
```

### Data Quality Notes

- **Missing Coordinates**: Some records have null lat/lon values
- **Data Completeness**: Contributing factors may be "Unspecified"
- **Geographic Coverage**: Primarily NYC area with some outliers
- **Update Lag**: Data is typically 1-2 days behind real-time

### Integration Configuration

```bash
# Environment variables
COLLISIONS_CSV_PATH=/path/to/Motor_Vehicle_Collisions_-_Crashes.csv
COLLISIONS_BATCH=10000
COLLISIONS_KAFKA_TOPIC=incidents_raw
```

### Database Schema

```sql
CREATE TABLE incidents (
  ts TIMESTAMPTZ NOT NULL,
  city TEXT,
  lat DOUBLE PRECISION,
  lon DOUBLE PRECISION,
  type TEXT,
  severity TEXT,
  source TEXT,
  text TEXT
);
```

### Usage in Risk Calculation

The aggregator service uses incident data for risk calculation:

- **Proximity Filtering**: Incidents within 500m of camera location
- **Time Window**: Last 20 minutes of incidents
- **Severity Weighting**: Injury incidents weighted higher than property damage
- **Density Calculation**: Number of incidents per unit area

### Alternative Data Sources

For other cities, consider:

- **Chicago**: https://data.cityofchicago.org/Transportation/Traffic-Crashes-Crashes/85ca-t3if
- **Los Angeles**: https://data.lacity.org/Public-Safety/Traffic-Collision-Data-from-2010-to-Present/d5tf-ez2w
- **San Francisco**: https://data.sfgov.org/Public-Safety/Police-Department-Incident-Reports-2018-to-Present/wg3w-h783

### Data Validation

Test data accessibility:
```bash
# Test SODA API
curl "https://data.cityofnewyork.us/resource/h9gi-nx95.json?$limit=5&$order=crash_date%20DESC"

# Test CSV download
curl -I "https://data.cityofnewyork.us/api/views/h9gi-nx95/rows.csv?accessType=DOWNLOAD"
```

Expected response: HTTP 200 with JSON data or CSV headers.
