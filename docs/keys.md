# API Keys & Credentials

## Required API Keys

### 1. Mapbox Token (Required)

**Purpose**: Map visualization in the Streamlit UI

**Where to get**: https://account.mapbox.com/access-tokens/

**Format**: `pk.eyJ1IjoieW91cnVzZXJuYW1lIiwiYSI6ImNsZXhhbXBsZTAwMDAwMHBqZXhhbXBsZSJ9.example_token_here`

**Environment Variable**: `MAPBOX_TOKEN`

**Free Tier**: 50,000 map loads per month

**Setup**:
1. Create account at https://account.mapbox.com/
2. Generate access token
3. Add to `.env` file: `MAPBOX_TOKEN=your_token_here`

## Optional API Keys

### 2. OpenWeatherMap API Key (Optional)

**Purpose**: Alternative weather data source (Open-Meteo is used by default)

**Where to get**: https://openweathermap.org/appid

**Format**: `32-character alphanumeric string`

**Environment Variable**: `OPENWEATHER_API_KEY`

**Free Tier**: 1,000 calls per day

**Setup**:
1. Sign up at https://openweathermap.org/
2. Generate API key
3. Add to `.env` file: `OPENWEATHER_API_KEY=your_key_here`

## Public APIs (No Key Required)

### 3. Open-Meteo Weather API

**Purpose**: Primary weather data source

**URL**: https://api.open-meteo.com/

**Rate Limit**: 10,000 requests per day

**No API key required**

### 4. NYC Open Data APIs

**Purpose**: Traffic incident data

**URLs**:
- CSV: https://data.cityofnewyork.us/api/views/h9gi-nx95/rows.csv?accessType=DOWNLOAD
- JSON: https://data.cityofnewyork.us/resource/h9gi-nx95.json

**Rate Limit**: No official limit

**No API key required**

### 5. NYC Traffic Cameras

**Purpose**: Real-time traffic camera images

**URL Pattern**: http://207.251.86.238/cctv{ID}.jpg

**No API key required**

## Environment Configuration

### Complete .env File

```bash
# Required - Mapbox Token
MAPBOX_TOKEN=pk.eyJ1IjoieW91cnVzZXJuYW1lIiwiYSI6ImNsZXhhbXBsZTAwMDAwMHBqZXhhbXBsZSJ9.example_token_here

# Optional - OpenWeatherMap (if using)
OPENWEATHER_API_KEY=your_32_character_key_here

# Database Configuration
POSTGRES_HOST=timescaledb
POSTGRES_PORT=5432
POSTGRES_DB=traf
POSTGRES_USER=traf
POSTGRES_PASSWORD=change-me

# Kafka Configuration
KAFKA_BROKERS=kafka:9092

# Replay Configuration
REPLAY_RATE_SEC=3
REPLAY_LOOP=1
REPLAY_SORT=mtime
CITY_DEFAULT=nyc

# Data Paths
DATA_ROOT=/Users/soumyadipsarkar/city-traffic-safety-mvp/2018-9-18_2018-9-20
COLLISIONS_CSV_PATH=/Users/soumyadipsarkar/city-traffic-safety-mvp/data/Motor_Vehicle_Collisions_-_Crashes.csv

# Weather Configuration
WEATHER_ENABLE=1
WEATHER_CITY_LAT=40.7549
WEATHER_CITY_LON=-73.9840
WEATHER_START_DATE=2018-09-18
WEATHER_END_DATE=2018-09-20
WEATHER_POLL_MIN=10

# Aggregator Configuration
INCIDENT_LOOKBACK_MIN=20
INCIDENT_RADIUS_M=500
HISTORICAL_MINUTES=5
USE_UTC=1
```

## Security Best Practices

### 1. Never Commit Keys to Version Control

```bash
# Add to .gitignore
.env
*.key
secrets/
```

### 2. Use Environment Variables

```python
import os
from dotenv import load_dotenv

load_dotenv()

MAPBOX_TOKEN = os.getenv('MAPBOX_TOKEN')
if not MAPBOX_TOKEN:
    raise ValueError("MAPBOX_TOKEN environment variable is required")
```

### 3. Validate Keys at Startup

```python
def validate_mapbox_token(token):
    """Validate Mapbox token format"""
    if not token:
        return False
    if not token.startswith('pk.'):
        return False
    if len(token) < 100:
        return False
    return True

def validate_openweather_key(key):
    """Validate OpenWeatherMap API key format"""
    if not key:
        return False
    if len(key) != 32:
        return False
    if not key.isalnum():
        return False
    return True
```

### 4. Handle Missing Keys Gracefully

```python
def get_weather_data(lat, lon):
    """Get weather data with fallback"""
    # Try OpenWeatherMap first if key is available
    if os.getenv('OPENWEATHER_API_KEY'):
        try:
            return get_openweather_data(lat, lon)
        except Exception as e:
            print(f"OpenWeatherMap failed: {e}")
    
    # Fallback to Open-Meteo
    return get_openmeteo_data(lat, lon)
```

## Testing API Keys

### Test Mapbox Token

```bash
# Test token validity
curl "https://api.mapbox.com/geocoding/v5/mapbox.places/New%20York.json?access_token=$MAPBOX_TOKEN"
```

Expected response:
```json
{
  "type": "FeatureCollection",
  "query": ["new", "york"],
  "features": [...],
  "attribution": "NOTICE: © 2024 Mapbox and its suppliers. All rights reserved. Use of this data is subject to the Mapbox Terms of Service."
}
```

### Test OpenWeatherMap Key

```bash
# Test API key
curl "https://api.openweathermap.org/data/2.5/weather?lat=40.7589&lon=-73.9851&appid=$OPENWEATHER_API_KEY"
```

Expected response:
```json
{
  "coord": {"lon": -73.99, "lat": 40.75},
  "weather": [...],
  "base": "stations",
  "main": {...},
  "visibility": 10000,
  "wind": {...},
  "clouds": {...},
  "dt": 1705329600,
  "sys": {...},
  "timezone": -18000,
  "id": 5128581,
  "name": "New York",
  "cod": 200
}
```

### Test Open-Meteo (No Key)

```bash
# Test Open-Meteo API
curl "https://api.open-meteo.com/v1/forecast?latitude=40.7549&longitude=-73.9840&current=temperature_2m,precipitation,wind_speed_10m,visibility&timezone=auto"
```

## Production Considerations

### 1. Key Rotation

- Rotate API keys regularly (every 90 days)
- Use different keys for different environments
- Monitor key usage and costs

### 2. Rate Limiting

- Implement client-side rate limiting
- Use exponential backoff for retries
- Monitor API usage and costs

### 3. Error Handling

```python
import time
import random

def api_call_with_retry(func, max_retries=3):
    """Make API call with exponential backoff"""
    for attempt in range(max_retries):
        try:
            return func()
        except Exception as e:
            if attempt == max_retries - 1:
                raise e
            
            # Exponential backoff with jitter
            delay = (2 ** attempt) + random.uniform(0, 1)
            time.sleep(delay)
```

### 4. Monitoring

- Set up alerts for API key failures
- Monitor usage and costs
- Track response times and error rates

## Troubleshooting

### Common Issues

1. **Invalid Mapbox token**:
   - Check token format (should start with `pk.`)
   - Verify token is active in Mapbox account
   - Check for typos in environment variable

2. **Rate limit exceeded**:
   - Check usage in API provider dashboard
   - Implement rate limiting in application
   - Consider upgrading to paid plan

3. **CORS errors**:
   - Ensure token has correct URL restrictions
   - Check domain configuration in API provider

4. **Missing environment variables**:
   - Verify `.env` file exists and is loaded
   - Check environment variable names
   - Ensure Docker containers have access to environment variables
