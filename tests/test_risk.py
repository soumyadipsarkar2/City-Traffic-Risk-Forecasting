"""
Tests for risk calculation utilities.
"""
import pytest
from datetime import datetime, timedelta
from libs.risk import (
    calculate_volume_spike,
    calculate_incident_risk,
    calculate_weather_risk,
    calculate_time_risk,
    get_risk_color,
    get_risk_level
)
from libs.schemas import Incident, WeatherNow


def test_calculate_volume_spike():
    """Test volume spike calculation."""
    # Normal case
    current_volume = 20
    historical_volumes = [10, 12, 15, 18, 16]
    spike = calculate_volume_spike(current_volume, historical_volumes)
    
    assert 0.0 <= spike <= 1.0
    assert spike > 0  # Should detect a spike
    
    # No spike case
    current_volume = 15
    historical_volumes = [14, 16, 15, 17, 16]
    spike = calculate_volume_spike(current_volume, historical_volumes)
    
    assert spike == 0.0  # No spike
    
    # Insufficient data
    spike = calculate_volume_spike(20, [])
    assert spike == 0.0


def test_calculate_incident_risk():
    """Test incident risk calculation."""
    camera_lat, camera_lon = 40.7589, -73.9851
    
    # Create test incidents
    incidents = [
        Incident(
            ts=datetime.now() - timedelta(minutes=5),
            city="nyc",
            lat=40.7590,  # Very close
            lon=-73.9850,
            type="collision",
            severity="major",
            source="test"
        ),
        Incident(
            ts=datetime.now() - timedelta(minutes=10),
            city="nyc",
            lat=40.8000,  # Far away
            lon=-73.9000,
            type="collision",
            severity="minor",
            source="test"
        ),
        Incident(
            ts=datetime.now() - timedelta(minutes=25),  # Too old
            city="nyc",
            lat=40.7590,
            lon=-73.9850,
            type="collision",
            severity="major",
            source="test"
        )
    ]
    
    risk = calculate_incident_risk(camera_lat, camera_lon, incidents)
    
    assert risk >= 0
    assert risk <= 2  # Should find 1-2 incidents within radius and time window


def test_calculate_weather_risk():
    """Test weather risk calculation."""
    # No weather data
    risk = calculate_weather_risk(None)
    assert risk == 0.0
    
    # Good weather
    good_weather = WeatherNow(
        ts=datetime.now(),
        city="nyc",
        lat=40.7589,
        lon=-73.9851,
        rain=0.0,
        wind_speed=5.0,
        visibility=10000.0
    )
    risk = calculate_weather_risk(good_weather)
    assert risk == 0.0
    
    # Bad weather
    bad_weather = WeatherNow(
        ts=datetime.now(),
        city="nyc",
        lat=40.7589,
        lon=-73.9851,
        rain=5.0,
        wind_speed=25.0,
        visibility=500.0
    )
    risk = calculate_weather_risk(bad_weather)
    assert risk > 0.0
    assert risk <= 1.0


def test_calculate_time_risk():
    """Test time-based risk calculation."""
    # Rush hour (weekday morning)
    rush_hour = datetime(2024, 1, 15, 8, 30)  # Monday 8:30 AM
    risk = calculate_time_risk(rush_hour)
    assert risk > 0.5  # Should be high risk
    
    # Off-peak (weekend afternoon)
    off_peak = datetime(2024, 1, 13, 14, 30)  # Saturday 2:30 PM
    risk = calculate_time_risk(off_peak)
    assert risk < 0.5  # Should be lower risk
    
    # Night time
    night = datetime(2024, 1, 15, 23, 30)  # Monday 11:30 PM
    risk = calculate_time_risk(night)
    assert risk < 0.5  # Should be lower risk


def test_get_risk_color():
    """Test risk color mapping."""
    assert get_risk_color(0.1) == "#00ff00"  # Green
    assert get_risk_color(0.5) == "#ffff00"  # Yellow
    assert get_risk_color(0.7) == "#ff8800"  # Orange
    assert get_risk_color(0.9) == "#ff0000"  # Red


def test_get_risk_level():
    """Test risk level mapping."""
    assert get_risk_level(0.1) == "Low"
    assert get_risk_level(0.5) == "Medium"
    assert get_risk_level(0.7) == "High"
    assert get_risk_level(0.9) == "Critical"
