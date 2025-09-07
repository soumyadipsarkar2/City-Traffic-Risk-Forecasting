"""
Pydantic schemas for data validation and serialization.
"""
from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field, ConfigDict


class CameraFrame(BaseModel):
    """Schema for camera frame data."""
    model_config = ConfigDict(ser_json_timedelta='iso8601')
    
    ts: datetime
    city: str
    camera_id: str
    lat: float
    lon: float
    jpg_b64: str
    url: Optional[str] = None


class CVDetection(BaseModel):
    """Schema for computer vision detection results."""
    ts: datetime
    city: str
    camera_id: str
    car: int = 0
    bus: int = 0
    truck: int = 0
    bike: int = 0
    person: int = 0
    
    @property
    def total_vehicles(self) -> int:
        """Calculate total vehicle count."""
        return self.car + self.bus + self.truck + self.bike


class Count1Min(BaseModel):
    """Schema for 1-minute aggregated counts."""
    ts: datetime
    city: str
    camera_id: str
    car: int = 0
    bus: int = 0
    truck: int = 0
    bike: int = 0
    person: int = 0
    
    @property
    def total_vehicles(self) -> int:
        """Calculate total vehicle count."""
        return self.car + self.bus + self.truck + self.bike


class Incident(BaseModel):
    """Schema for traffic incidents."""
    ts: datetime
    city: str
    lat: float
    lon: float
    type: str
    severity: str
    source: str
    text: Optional[str] = None


class WeatherNow(BaseModel):
    """Schema for current weather data."""
    ts: datetime
    city: str
    lat: float
    lon: float
    rain: float = 0.0
    wind_speed: float = 0.0
    visibility: float = 0.0
    temperature: Optional[float] = None
    humidity: Optional[float] = None


class Prediction(BaseModel):
    """Schema for traffic volume predictions."""
    ts: datetime
    city: str
    camera_id: str
    horizon_min: int
    volume_pred: float
    volume_ci_low: float
    volume_ci_high: float
    risk: float


class CameraMeta(BaseModel):
    """Schema for camera metadata."""
    camera_id: str
    city: str
    lat: float
    lon: float
    label: str
    created_at: Optional[datetime] = None


class RiskFactors(BaseModel):
    """Schema for risk calculation factors."""
    volume_spike: float = 0.0  # Volume increase vs baseline
    nearby_incidents: int = 0  # Number of incidents within radius
    weather_risk: float = 0.0  # Weather-related risk (rain, visibility)
    time_of_day: float = 0.0  # Time-based risk factor
    
    def calculate_risk(self) -> float:
        """Calculate overall risk score (0-1)."""
        # Simple weighted combination
        risk = (
            min(self.volume_spike * 0.3, 0.3) +
            min(self.nearby_incidents * 0.2, 0.2) +
            min(self.weather_risk * 0.3, 0.3) +
            min(self.time_of_day * 0.2, 0.2)
        )
        return min(risk, 1.0)


class APIResponse(BaseModel):
    """Generic API response schema."""
    success: bool
    data: Optional[Dict[str, Any]] = None
    message: Optional[str] = None
    error: Optional[str] = None


class WebSocketMessage(BaseModel):
    """Schema for WebSocket messages."""
    type: str  # 'count_update', 'incident_update', 'prediction_update'
    data: Dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.now)
