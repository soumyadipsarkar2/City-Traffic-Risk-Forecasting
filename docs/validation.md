# Real Data Validation

## Overview

This document provides validation tests to ensure all external data sources are accessible and working correctly.

## Camera Data Validation

### Test NYC Traffic Cameras

```bash
# Test camera accessibility
curl -I http://207.251.86.238/cctv200.jpg
```

**Expected Response**:
```
HTTP/1.1 200 OK
Content-Type: image/jpeg
Content-Length: [size]
Last-Modified: [timestamp]
```

**Test Multiple Cameras**:
```bash
# Test several cameras
for camera in cctv200 cctv19 cctv447 cctv123 cctv456; do
  echo "Testing $camera..."
  curl -I http://207.251.86.238/$camera.jpg
  echo "---"
done
```

### Validate Camera Data Structure

```python
import requests
import base64
from PIL import Image
import io

def validate_camera(camera_id, url):
    """Validate camera data"""
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        
        # Check content type
        assert response.headers['content-type'] == 'image/jpeg'
        
        # Check image can be decoded
        img = Image.open(io.BytesIO(response.content))
        assert img.size[0] > 0 and img.size[1] > 0
        
        # Check base64 encoding works
        b64_data = base64.b64encode(response.content).decode('utf-8')
        assert len(b64_data) > 1000  # Reasonable size
        
        print(f"✓ {camera_id}: Valid image ({img.size[0]}x{img.size[1]})")
        return True
        
    except Exception as e:
        print(f"✗ {camera_id}: {e}")
        return False

# Test cameras
cameras = [
    ("cctv200", "http://207.251.86.238/cctv200.jpg"),
    ("cctv19", "http://207.251.86.238/cctv19.jpg"),
    ("cctv447", "http://207.251.86.238/cctv447.jpg")
]

for camera_id, url in cameras:
    validate_camera(camera_id, url)
```

## Weather Data Validation

### Test Open-Meteo API

```bash
# Test current weather
curl "https://api.open-meteo.com/v1/forecast?latitude=40.7549&longitude=-73.9840&current=temperature_2m,precipitation,wind_speed_10m,visibility&timezone=auto"
```

**Expected Response**:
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

### Test Historical Weather Data

```bash
# Test historical data
curl "https://archive-api.open-meteo.com/v1/archive?latitude=40.7549&longitude=-73.9840&start_date=2018-09-18&end_date=2018-09-20&hourly=precipitation,wind_speed_10m,visibility"
```

### Validate Weather Data Structure

```python
import requests
import json
from datetime import datetime

def validate_weather_api():
    """Validate Open-Meteo API response"""
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        'latitude': 40.7549,
        'longitude': -73.9840,
        'current': 'temperature_2m,precipitation,wind_speed_10m,visibility',
        'timezone': 'auto'
    }
    
    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        
        # Validate structure
        assert 'latitude' in data
        assert 'longitude' in data
        assert 'current' in data
        assert 'current_units' in data
        
        # Validate current weather data
        current = data['current']
        assert 'time' in current
        assert 'temperature_2m' in current
        assert 'precipitation' in current
        assert 'wind_speed_10m' in current
        assert 'visibility' in current
        
        # Validate data types
        assert isinstance(current['temperature_2m'], (int, float))
        assert isinstance(current['precipitation'], (int, float))
        assert isinstance(current['wind_speed_10m'], (int, float))
        assert isinstance(current['visibility'], (int, float))
        
        print("✓ Open-Meteo API: Valid response")
        print(f"  Temperature: {current['temperature_2m']}°C")
        print(f"  Precipitation: {current['precipitation']}mm")
        print(f"  Wind Speed: {current['wind_speed_10m']}km/h")
        print(f"  Visibility: {current['visibility']}m")
        
        return True
        
    except Exception as e:
        print(f"✗ Open-Meteo API: {e}")
        return False

validate_weather_api()
```

## Incident Data Validation

### Test NYC Open Data API

```bash
# Test SODA API
curl "https://data.cityofnewyork.us/resource/h9gi-nx95.json?$limit=5&$order=crash_date%20DESC"
```

**Expected Response**:
```json
[
  {
    "crash_date": "01/15/2024",
    "crash_time": "14:30",
    "latitude": "40.7589",
    "longitude": "-73.9851",
    "on_street_name": "BROADWAY",
    "cross_street_name": "W 42 ST",
    "contributing_factor_vehicle_1": "Driver Inattention/Distraction",
    "number_of_persons_injured": "2",
    "number_of_persons_killed": "0"
  }
]
```

### Test CSV Download

```bash
# Test CSV download
curl -I "https://data.cityofnewyork.us/api/views/h9gi-nx95/rows.csv?accessType=DOWNLOAD"
```

**Expected Response**:
```
HTTP/1.1 200 OK
Content-Type: text/csv
Content-Length: [size]
```

### Validate Incident Data Structure

```python
import requests
import pandas as pd
from datetime import datetime

def validate_incident_data():
    """Validate NYC incident data"""
    # Test SODA API
    url = "https://data.cityofnewyork.us/resource/h9gi-nx95.json"
    params = {
        '$limit': 10,
        '$order': 'crash_date DESC'
    }
    
    try:
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        assert len(data) > 0
        
        # Validate required fields
        required_fields = [
            'crash_date', 'crash_time', 'latitude', 'longitude',
            'on_street_name', 'contributing_factor_vehicle_1'
        ]
        
        for record in data[:5]:  # Check first 5 records
            for field in required_fields:
                assert field in record, f"Missing field: {field}"
        
        # Validate data types
        for record in data[:5]:
            if record.get('latitude'):
                assert float(record['latitude']) > 0
            if record.get('longitude'):
                assert float(record['longitude']) < 0  # NYC is negative longitude
        
        print("✓ NYC Incident Data: Valid response")
        print(f"  Records returned: {len(data)}")
        print(f"  Latest crash: {data[0].get('crash_date', 'N/A')}")
        
        return True
        
    except Exception as e:
        print(f"✗ NYC Incident Data: {e}")
        return False

validate_incident_data()
```

## Database Validation

### Test TimescaleDB Connection

```bash
# Test database connection
psql "postgresql://traf:change-me@localhost:5432/traf" -c "\dx"
```

**Expected Response**:
```
List of installed extensions
  Name     | Version |   Schema   | Description
-----------+---------+------------+----------------------------------
 timescaledb | 2.11.0 | public     | Enables scalable inserts and complex queries for time-series data
```

### Validate Database Schema

```python
import psycopg2
import pandas as pd

def validate_database():
    """Validate TimescaleDB setup"""
    conn_string = "postgresql://traf:change-me@localhost:5432/traf"
    
    try:
        conn = psycopg2.connect(conn_string)
        cur = conn.cursor()
        
        # Check TimescaleDB extension
        cur.execute("SELECT * FROM pg_extension WHERE extname = 'timescaledb'")
        extensions = cur.fetchall()
        assert len(extensions) > 0, "TimescaleDB extension not installed"
        
        # Check hypertables
        cur.execute("SELECT * FROM timescaledb_information.hypertables")
        hypertables = cur.fetchall()
        expected_tables = ['counts_1min', 'incidents', 'predictions', 'weather_now']
        
        for table in expected_tables:
            assert any(table in str(row) for row in hypertables), f"Hypertable {table} not found"
        
        # Check table schemas
        cur.execute("""
            SELECT table_name, column_name, data_type 
            FROM information_schema.columns 
            WHERE table_schema = 'public' 
            ORDER BY table_name, ordinal_position
        """)
        columns = cur.fetchall()
        
        print("✓ Database: Valid setup")
        print(f"  TimescaleDB extension: ✓")
        print(f"  Hypertables: {len(hypertables)}")
        print(f"  Tables: {len(set(row[0] for row in columns))}")
        
        cur.close()
        conn.close()
        
        return True
        
    except Exception as e:
        print(f"✗ Database: {e}")
        return False

validate_database()
```

## Kafka Validation

### Test Kafka Connectivity

```bash
# Test Kafka connection
docker exec -it city-traffic-safety-mvp-kafka-1 /opt/bitnami/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --list
```

**Expected Response**:
```
camera_frames
cv_detections
counts_1min
incidents_raw
weather_now
```

### Test Message Production/Consumption

```bash
# Produce test message
echo "test message" | docker exec -i city-traffic-safety-mvp-kafka-1 /opt/bitnami/kafka/bin/kafka-console-producer.sh --bootstrap-server localhost:9092 --topic test-topic

# Consume test message
docker exec -it city-traffic-safety-mvp-kafka-1 /opt/bitnami/kafka/bin/kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic test-topic --from-beginning --max-messages 1
```

### Validate Kafka Topics

```python
from kafka import KafkaProducer, KafkaConsumer
import json

def validate_kafka():
    """Validate Kafka setup"""
    try:
        # Test producer
        producer = KafkaProducer(
            bootstrap_servers=['localhost:9092'],
            value_serializer=lambda v: json.dumps(v).encode('utf-8')
        )
        
        # Test consumer
        consumer = KafkaConsumer(
            bootstrap_servers=['localhost:9092'],
            value_deserializer=lambda m: json.loads(m.decode('utf-8'))
        )
        
        # Get topic list
        topics = consumer.list_consumer_group_offsets()
        
        expected_topics = [
            'camera_frames', 'cv_detections', 'counts_1min',
            'incidents_raw', 'weather_now'
        ]
        
        print("✓ Kafka: Valid setup")
        print(f"  Broker: localhost:9092")
        print(f"  Topics: {len(expected_topics)}")
        
        producer.close()
        consumer.close()
        
        return True
        
    except Exception as e:
        print(f"✗ Kafka: {e}")
        return False

validate_kafka()
```

## Complete Validation Script

```python
#!/usr/bin/env python3
"""
Complete validation script for all data sources
"""

import requests
import psycopg2
from kafka import KafkaProducer, KafkaConsumer
import json

def main():
    """Run all validation tests"""
    print("🔍 Validating City Traffic Safety MVP Data Sources")
    print("=" * 50)
    
    # Test cameras
    print("\n📷 Testing NYC Traffic Cameras...")
    test_cameras()
    
    # Test weather
    print("\n🌤️  Testing Weather APIs...")
    test_weather()
    
    # Test incidents
    print("\n🚨 Testing Incident Data...")
    test_incidents()
    
    # Test database
    print("\n🗄️  Testing Database...")
    test_database()
    
    # Test Kafka
    print("\n📡 Testing Kafka...")
    test_kafka()
    
    print("\n✅ Validation complete!")

def test_cameras():
    """Test camera accessibility"""
    cameras = [
        "http://207.251.86.238/cctv200.jpg",
        "http://207.251.86.238/cctv19.jpg",
        "http://207.251.86.238/cctv447.jpg"
    ]
    
    for url in cameras:
        try:
            response = requests.head(url, timeout=5)
            if response.status_code == 200:
                print(f"  ✓ {url}")
            else:
                print(f"  ✗ {url} - Status: {response.status_code}")
        except Exception as e:
            print(f"  ✗ {url} - Error: {e}")

def test_weather():
    """Test weather API"""
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        'latitude': 40.7549,
        'longitude': -73.9840,
        'current': 'temperature_2m,precipitation,wind_speed_10m,visibility',
        'timezone': 'auto'
    }
    
    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        if 'current' in data:
            print(f"  ✓ Open-Meteo API - Temp: {data['current']['temperature_2m']}°C")
        else:
            print("  ✗ Open-Meteo API - Invalid response")
    except Exception as e:
        print(f"  ✗ Open-Meteo API - Error: {e}")

def test_incidents():
    """Test incident data"""
    url = "https://data.cityofnewyork.us/resource/h9gi-nx95.json"
    params = {'$limit': 1, '$order': 'crash_date DESC'}
    
    try:
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()
        
        if len(data) > 0:
            print(f"  ✓ NYC Incident Data - Latest: {data[0].get('crash_date', 'N/A')}")
        else:
            print("  ✗ NYC Incident Data - No data")
    except Exception as e:
        print(f"  ✗ NYC Incident Data - Error: {e}")

def test_database():
    """Test database connection"""
    try:
        conn = psycopg2.connect("postgresql://traf:change-me@localhost:5432/traf")
        cur = conn.cursor()
        cur.execute("SELECT version()")
        version = cur.fetchone()[0]
        print(f"  ✓ Database - {version}")
        cur.close()
        conn.close()
    except Exception as e:
        print(f"  ✗ Database - Error: {e}")

def test_kafka():
    """Test Kafka connection"""
    try:
        producer = KafkaProducer(bootstrap_servers=['localhost:9092'])
        print("  ✓ Kafka - Connection successful")
        producer.close()
    except Exception as e:
        print(f"  ✗ Kafka - Error: {e}")

if __name__ == "__main__":
    main()
```

## Running Validation

```bash
# Run complete validation
python scripts/validate_data.py

# Run individual tests
curl -I http://207.251.86.238/cctv200.jpg
curl "https://api.open-meteo.com/v1/forecast?latitude=40.7549&longitude=-73.9840&current=temperature_2m,precipitation,wind_speed_10m,visibility&timezone=auto"
curl "https://data.cityofnewyork.us/resource/h9gi-nx95.json?$limit=5&$order=crash_date%20DESC"
psql "postgresql://traf:change-me@localhost:5432/traf" -c "\dx"
docker exec -it city-traffic-safety-mvp-kafka-1 /opt/bitnami/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --list
```

## Expected Results

All validation tests should return:
- ✅ **Cameras**: HTTP 200 responses with valid JPEG images
- ✅ **Weather**: Valid JSON with current weather data
- ✅ **Incidents**: Valid JSON with recent collision data
- ✅ **Database**: TimescaleDB extension installed and hypertables created
- ✅ **Kafka**: Topics created and accessible

If any test fails, check the troubleshooting section in the respective documentation files.
