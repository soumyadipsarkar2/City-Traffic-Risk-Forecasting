"""
Risk calculation utilities for traffic safety assessment.
"""
import math
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from .schemas import RiskFactors, Count1Min, Incident, WeatherNow


def calculate_volume_spike(current_volume: int, historical_volumes: List[int], window_minutes: int = 5) -> float:
    """
    Calculate volume spike factor based on current vs historical volumes.
    
    Args:
        current_volume: Current minute's vehicle count
        historical_volumes: List of recent vehicle counts
        window_minutes: Time window for comparison
    
    Returns:
        Spike factor (0-1, where 1 is maximum risk)
    """
    if not historical_volumes or len(historical_volumes) < window_minutes:
        return 0.0
    
    # Calculate baseline (average of last N minutes)
    baseline = sum(historical_volumes[-window_minutes:]) / window_minutes
    
    if baseline == 0:
        return 0.0 if current_volume == 0 else 1.0
    
    # Calculate spike ratio
    spike_ratio = current_volume / baseline
    
    # Normalize to 0-1 scale (exponential decay for high ratios)
    if spike_ratio <= 1.0:
        return 0.0
    elif spike_ratio <= 2.0:
        return (spike_ratio - 1.0) * 0.5  # Linear growth from 0-0.5
    else:
        return min(0.5 + (spike_ratio - 2.0) * 0.1, 1.0)  # Slower growth above 2x


def calculate_incident_risk(
    camera_lat: float, 
    camera_lon: float, 
    incidents: List[Incident], 
    radius_km: float = 0.5,
    time_window_minutes: int = 20
) -> int:
    """
    Calculate incident risk based on nearby incidents.
    
    Args:
        camera_lat: Camera latitude
        camera_lon: Camera longitude
        incidents: List of recent incidents
        radius_km: Search radius in kilometers
        time_window_minutes: Time window for recent incidents
    
    Returns:
        Number of incidents within radius and time window
    """
    from .geo import haversine_distance
    
    cutoff_time = datetime.now() - timedelta(minutes=time_window_minutes)
    
    nearby_incidents = 0
    for incident in incidents:
        # Check time window
        if incident.ts < cutoff_time:
            continue
            
        # Check distance
        distance = haversine_distance(
            camera_lat, camera_lon,
            incident.lat, incident.lon
        )
        
        if distance <= radius_km:
            nearby_incidents += 1
    
    return nearby_incidents


def calculate_weather_risk(weather: Optional[WeatherNow]) -> float:
    """
    Calculate weather-related risk factor.
    
    Args:
        weather: Current weather data
    
    Returns:
        Weather risk factor (0-1)
    """
    if not weather:
        return 0.0
    
    risk = 0.0
    
    # Rain risk (0-0.4)
    if weather.rain > 0:
        risk += min(weather.rain * 0.1, 0.4)
    
    # Visibility risk (0-0.3)
    if weather.visibility < 1000:  # Less than 1km visibility
        risk += 0.3
    elif weather.visibility < 5000:  # Less than 5km visibility
        risk += 0.1
    
    # Wind risk (0-0.3)
    if weather.wind_speed > 20:  # Strong winds
        risk += 0.3
    elif weather.wind_speed > 10:  # Moderate winds
        risk += 0.1
    
    return min(risk, 1.0)


def calculate_time_risk(current_time: Optional[datetime] = None) -> float:
    """
    Calculate time-based risk factor.
    
    Args:
        current_time: Current datetime (defaults to now)
    
    Returns:
        Time risk factor (0-1)
    """
    if current_time is None:
        current_time = datetime.now()
    
    hour = current_time.hour
    weekday = current_time.weekday()  # 0=Monday, 6=Sunday
    
    # Rush hour risk (7-9 AM, 5-7 PM on weekdays)
    if weekday < 5:  # Weekday
        if 7 <= hour <= 9 or 17 <= hour <= 19:
            return 0.8
        elif 6 <= hour <= 10 or 16 <= hour <= 20:
            return 0.4
        else:
            return 0.1
    else:  # Weekend
        if 10 <= hour <= 18:
            return 0.3
        else:
            return 0.1


def calculate_comprehensive_risk(
    camera_id: str,
    camera_lat: float,
    camera_lon: float,
    current_volume: int,
    historical_volumes: List[int],
    incidents: List[Incident],
    weather: Optional[WeatherNow] = None,
    current_time: Optional[datetime] = None
) -> RiskFactors:
    """
    Calculate comprehensive risk factors for a camera location.
    
    Args:
        camera_id: Camera identifier
        camera_lat: Camera latitude
        camera_lon: Camera longitude
        current_volume: Current vehicle count
        historical_volumes: Recent vehicle counts
        incidents: Recent incidents
        weather: Current weather data
        current_time: Current time
    
    Returns:
        RiskFactors object with all risk components
    """
    volume_spike = calculate_volume_spike(current_volume, historical_volumes)
    nearby_incidents = calculate_incident_risk(camera_lat, camera_lon, incidents)
    weather_risk = calculate_weather_risk(weather)
    time_risk = calculate_time_risk(current_time)
    
    return RiskFactors(
        volume_spike=volume_spike,
        nearby_incidents=nearby_incidents,
        weather_risk=weather_risk,
        time_of_day=time_risk
    )


def get_risk_color(risk_score: float) -> str:
    """
    Get color code for risk visualization.
    
    Args:
        risk_score: Risk score (0-1)
    
    Returns:
        Hex color code
    """
    if risk_score < 0.3:
        return "#00ff00"  # Green
    elif risk_score < 0.6:
        return "#ffff00"  # Yellow
    elif risk_score < 0.8:
        return "#ff8800"  # Orange
    else:
        return "#ff0000"  # Red


def get_risk_level(risk_score: float) -> str:
    """
    Get human-readable risk level.
    
    Args:
        risk_score: Risk score (0-1)
    
    Returns:
        Risk level string
    """
    if risk_score < 0.3:
        return "Low"
    elif risk_score < 0.6:
        return "Medium"
    elif risk_score < 0.8:
        return "High"
    else:
        return "Critical"
