# Weather API Setup

## Open-Meteo (Recommended - No API Key Required)

Open-Meteo provides free weather data without requiring an API key. It offers both current weather and historical archive data.

### Current Weather API

**Endpoint**: `https://api.open-meteo.com/v1/forecast`

**Example Request**:
```bash
curl "https://api.open-meteo.com/v1/forecast?latitude=40.7549&longitude=-73.9840&current=temperature_2m,precipitation,wind_speed_10m,visibility&timezone=auto"
```

**Response**:
```json
{
  "latitude": 40.75,
  "longitude": -73.99,
  "generationtime_ms": 0.123,
  "utc_offset_seconds": -18000,
  "timezone": "America/New_York",
  "timezone_abbreviation": "EST",
  "elevation": 10.0,
  "current_units": {
    "time": "iso8601",
    "interval": "seconds",
    "temperature_2m": "°C",
    "precipitation": "mm",
    "wind_speed_10m": "km/h",
    "visibility": "m"
  },
  "current": {
    "time": "2024-01-15T14:00",
    "interval": 900,
    "temperature_2m": 5.2,
    "precipitation": 0.0,
    "wind_speed_10m": 12.5,
    "visibility": 10000.0
  }
}
```

### Historical Archive API

**Endpoint**: `https://archive-api.open-meteo.com/v1/archive`

**Example Request**:
```bash
curl "https://archive-api.open-meteo.com/v1/archive?latitude=40.7549&longitude=-73.9840&start_date=2018-09-18&end_date=2018-09-20&hourly=precipitation,wind_speed_10m,visibility"
```

### Parameters

- **latitude/longitude**: GPS coordinates
- **current**: Comma-separated list of current weather variables
- **hourly**: Comma-separated list of hourly weather variables
- **start_date/end_date**: Date range for historical data (YYYY-MM-DD)
- **timezone**: Timezone for response (auto, UTC, or specific timezone)

### Available Weather Variables

- `temperature_2m`: Air temperature at 2m height
- `precipitation`: Total precipitation (rain, showers, snow)
- `wind_speed_10m`: Wind speed at 10m height
- `visibility`: Horizontal visibility
- `relative_humidity_2m`: Relative humidity at 2m height
- `pressure_msl`: Atmospheric air pressure

### Rate Limits

- **Free tier**: 10,000 requests/day
- **No API key required**
- **No rate limiting per second**

## OpenWeatherMap (Alternative - Requires API Key)

If you prefer OpenWeatherMap, you can get a free API key.

### Sign Up

1. Visit: https://openweathermap.org/appid
2. Create a free account
3. Generate an API key

### Current Weather API

**Endpoint**: `https://api.openweathermap.org/data/2.5/weather`

**Example Request**:
```bash
curl "https://api.openweathermap.org/data/2.5/weather?lat=40.7549&lon=-73.9840&units=metric&appid=YOUR_OWM_API_KEY"
```

**Response**:
```json
{
  "coord": {
    "lon": -73.99,
    "lat": 40.75
  },
  "weather": [
    {
      "id": 800,
      "main": "Clear",
      "description": "clear sky",
      "icon": "01d"
    }
  ],
  "base": "stations",
  "main": {
    "temp": 5.2,
    "feels_like": 2.1,
    "temp_min": 3.0,
    "temp_max": 7.0,
    "pressure": 1013,
    "humidity": 65
  },
  "visibility": 10000,
  "wind": {
    "speed": 3.5,
    "deg": 230
  },
  "clouds": {
    "all": 0
  },
  "dt": 1705329600,
  "sys": {
    "type": 2,
    "id": 2039034,
    "country": "US",
    "sunrise": 1705312345,
    "sunset": 1705345678
  },
  "timezone": -18000,
  "id": 5128581,
  "name": "New York",
  "cod": 200
}
```

### Rate Limits

- **Free tier**: 1,000 calls/day
- **60 calls/minute**
- **Requires API key**

## Configuration

### Environment Variables

```bash
# Open-Meteo (no key required)
WEATHER_ENABLE=1
WEATHER_CITY_LAT=40.7549
WEATHER_CITY_LON=-73.9840
WEATHER_START_DATE=2018-09-18
WEATHER_END_DATE=2018-09-20
WEATHER_POLL_MIN=10

# OpenWeatherMap (if using)
OPENWEATHER_API_KEY=your_api_key_here
```

### Database Schema

Weather data is stored in the `weather_now` table:

```sql
CREATE TABLE weather_now (
  ts TIMESTAMPTZ NOT NULL,
  city TEXT NOT NULL,
  rain DOUBLE PRECISION,
  wind DOUBLE PRECISION,
  visibility DOUBLE PRECISION
);
```

### Integration Notes

- **Open-Meteo is recommended** for this project (no API key, higher rate limits)
- Weather data is polled every 10 minutes by default
- Historical data can be backfilled for specific date ranges
- All timestamps are stored in UTC
- Weather data is used for risk calculation in the aggregator service
