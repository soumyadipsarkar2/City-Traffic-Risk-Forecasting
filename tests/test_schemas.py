"""
Tests for Pydantic schemas.
"""
import pytest
from datetime import datetime
from libs.schemas import CameraFrame, CVDetection, Count1Min, Incident, WeatherNow, RiskFactors


def test_camera_frame():
    """Test CameraFrame schema."""
    frame = CameraFrame(
        ts=datetime.now(),
        city="nyc",
        camera_id="cam_1",
        lat=40.7589,
        lon=-73.9851,
        jpg_b64="base64_encoded_image"
    )
    
    assert frame.city == "nyc"
    assert frame.camera_id == "cam_1"
    assert frame.lat == 40.7589
    assert frame.lon == -73.9851


def test_cv_detection():
    """Test CVDetection schema."""
    detection = CVDetection(
        ts=datetime.now(),
        city="nyc",
        camera_id="cam_1",
        car=10,
        bus=2,
        truck=1,
        bike=3,
        person=5
    )
    
    assert detection.total_vehicles == 16  # 10 + 2 + 1 + 3
    assert detection.car == 10
    assert detection.person == 5


def test_count_1min():
    """Test Count1Min schema."""
    count = Count1Min(
        ts=datetime.now(),
        city="nyc",
        camera_id="cam_1",
        car=12,
        bus=1,
        truck=2,
        bike=4,
        person=6
    )
    
    assert count.total_vehicles == 19  # 12 + 1 + 2 + 4
    assert count.person == 6


def test_incident():
    """Test Incident schema."""
    incident = Incident(
        ts=datetime.now(),
        city="nyc",
        lat=40.7589,
        lon=-73.9851,
        type="collision",
        severity="major",
        source="csv",
        text="Vehicle collision at intersection"
    )
    
    assert incident.type == "collision"
    assert incident.severity == "major"
    assert incident.lat == 40.7589


def test_weather_now():
    """Test WeatherNow schema."""
    weather = WeatherNow(
        ts=datetime.now(),
        city="nyc",
        lat=40.7589,
        lon=-73.9851,
        rain=2.5,
        wind_speed=15.0,
        visibility=5000.0,
        temperature=22.0,
        humidity=65.0
    )
    
    assert weather.rain == 2.5
    assert weather.wind_speed == 15.0
    assert weather.visibility == 5000.0


def test_risk_factors():
    """Test RiskFactors schema and calculation."""
    risk = RiskFactors(
        volume_spike=0.5,
        nearby_incidents=2,
        weather_risk=0.3,
        time_of_day=0.8
    )
    
    calculated_risk = risk.calculate_risk()
    assert 0.0 <= calculated_risk <= 1.0
    assert calculated_risk > 0  # Should be positive with these inputs
