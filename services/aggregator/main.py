"""
Aggregator service that processes CV detections and creates 1-minute aggregates.
"""
import os
import sys
import signal
from datetime import datetime, timedelta, timezone
from collections import defaultdict
from typing import Dict, List, Any, Optional
from functools import lru_cache
from math import radians, sin, cos, sqrt, atan2
from loguru import logger
import sys
sys.path.append('/app')

from libs.kafka_utils import get_consumer, get_producer, safe_send, safe_commit
from libs.schemas import CVDetection, Count1Min, Prediction
from libs.risk import calculate_comprehensive_risk
from sqlalchemy import create_engine, text

# Environment configuration
INCIDENT_LOOKBACK_MIN = int(os.getenv("INCIDENT_LOOKBACK_MIN", "20"))
INCIDENT_RADIUS_M = float(os.getenv("INCIDENT_RADIUS_M", "500"))
HISTORICAL_MINUTES = int(os.getenv("HISTORICAL_MINUTES", "5"))
USE_UTC = os.getenv("USE_UTC", "1") == "1"

# UTC helpers
def utcnow() -> datetime:
    """Get current UTC time."""
    return datetime.now(timezone.utc)

def to_minute_utc(ts: datetime) -> datetime:
    """Convert timestamp to UTC minute bucket."""
    ts = ts if ts.tzinfo else ts.replace(tzinfo=timezone.utc)
    return ts.astimezone(timezone.utc).replace(second=0, microsecond=0, tzinfo=timezone.utc)

def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate distance between two points in meters using Haversine formula."""
    R = 6371000.0  # Earth radius in meters
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat/2)**2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon/2)**2
    return R * 2 * atan2(sqrt(a), sqrt(1-a))


class Aggregator:
    """Aggregator for 1-minute traffic counts."""
    
    def __init__(self):
        self.consumer = get_consumer('cv_detections', 'aggregator_group')
        self.producer = get_producer()
        self.db_engine = self.get_db_connection()
        
        # Buffer for aggregating detections
        self.detection_buffer = defaultdict(list)
        
        # Last flush time
        self.last_flush = utcnow()
        
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        logger.info("Aggregator initialized")
    
    def get_db_connection(self):
        """Create database connection."""
        db_url = f"postgresql://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}@{os.getenv('POSTGRES_HOST')}:{os.getenv('POSTGRES_PORT')}/{os.getenv('POSTGRES_DB')}"
        return create_engine(db_url)
    
    def get_minute_bucket(self, timestamp: datetime) -> datetime:
        """Get minute bucket for timestamp."""
        return to_minute_utc(timestamp)
    
    def add_detection(self, detection: CVDetection):
        """Add detection to buffer."""
        minute_bucket = self.get_minute_bucket(detection.ts)
        key = (detection.camera_id, minute_bucket)
        
        self.detection_buffer[key].append(detection)
        logger.debug(f"Added detection for {detection.camera_id} at {minute_bucket}")
    
    def aggregate_detections(self, detections: List[CVDetection]) -> Count1Min:
        """Aggregate detections into 1-minute count."""
        if not detections:
            return None
        
        # Use first detection for metadata
        first_detection = detections[0]
        
        # Sum all counts
        total_car = sum(d.car for d in detections)
        total_bus = sum(d.bus for d in detections)
        total_truck = sum(d.truck for d in detections)
        total_bike = sum(d.bike for d in detections)
        total_person = sum(d.person for d in detections)
        
        # Create aggregated count
        count = Count1Min(
            ts=self.get_minute_bucket(first_detection.ts),
            city=first_detection.city,
            camera_id=first_detection.camera_id,
            car=total_car,
            bus=total_bus,
            truck=total_truck,
            bike=total_bike,
            person=total_person
        )
        
        return count
    
    def get_historical_volumes(self, camera_id: str, minutes: int = None) -> List[int]:
        """Get historical vehicle volumes for risk calculation."""
        if minutes is None:
            minutes = HISTORICAL_MINUTES
            
        try:
            with self.db_engine.connect() as conn:
                result = conn.execute(text("""
                    SELECT (car + bus + truck) AS total_vehicles 
                    FROM counts_1min 
                    WHERE camera_id = :camera_id 
                    ORDER BY ts DESC 
                    LIMIT :minutes
                """), {
                    'camera_id': camera_id,
                    'minutes': minutes
                })
                
                volumes = [row[0] for row in result]
                return volumes
                
        except Exception as e:
            logger.error(f"Failed to get historical volumes: {e}")
            return []
    
    @lru_cache(maxsize=1024)
    def get_camera_meta(self, camera_id: str) -> Optional[Dict[str, Any]]:
        """Get camera metadata with caching."""
        try:
            with self.db_engine.connect() as conn:
                row = conn.execute(text("""
                    SELECT camera_id, city, lat, lon, label
                    FROM camera_meta
                    WHERE camera_id = :camera_id
                    LIMIT 1
                """), {"camera_id": camera_id}).fetchone()
                
                if not row:
                    return None
                    
                return {
                    "camera_id": row[0],
                    "city": row[1], 
                    "lat": row[2],
                    "lon": row[3],
                    "label": row[4]
                }
        except Exception as e:
            logger.error(f"Failed to get camera meta for {camera_id}: {e}")
            return None

    def get_recent_incidents_near(self, cam_lat: float, cam_lon: float, minutes: int = None, radius_m: float = None) -> List[Dict[str, Any]]:
        """Get recent incidents within radius for risk calculation."""
        if minutes is None:
            minutes = INCIDENT_LOOKBACK_MIN
        if radius_m is None:
            radius_m = INCIDENT_RADIUS_M
            
        try:
            cutoff_time = utcnow() - timedelta(minutes=minutes)
            with self.db_engine.connect() as conn:
                rows = conn.execute(text("""
                    SELECT lat, lon, type, severity, ts
                    FROM incidents
                    WHERE ts >= :cutoff_time
                """), {"cutoff_time": cutoff_time}).fetchall()
                
            near = []
            for lat, lon, itype, sev, ts in rows:
                if lat is None or lon is None:
                    continue
                if haversine_m(cam_lat, cam_lon, lat, lon) <= radius_m:
                    near.append({
                        "lat": lat, 
                        "lon": lon, 
                        "type": itype, 
                        "severity": sev, 
                        "ts": ts
                    })
            return near
        except Exception as e:
            logger.error(f"get_recent_incidents_near failed: {e}")
            return []

    def get_recent_weather(self, city: str) -> Optional[Dict[str, Any]]:
        """Get most recent weather data for the city."""
        try:
            with self.db_engine.connect() as conn:
                row = conn.execute(text("""
                    SELECT ts, rain, wind_speed, visibility, temperature, humidity
                    FROM weather
                    WHERE city = :city
                    ORDER BY ts DESC
                    LIMIT 1
                """), {"city": city}).fetchone()
                
            if not row:
                logger.warning(f"No weather data for city={city}; proceeding without weather.")
                return None
                
            return {
                "ts": row[0],
                "rain": row[1] or 0.0,
                "wind_speed": row[2] or 0.0,
                "visibility": row[3] or 10000.0,
                "temperature": row[4],
                "humidity": row[5]
            }
        except Exception as e:
            logger.error(f"get_recent_weather failed: {e}")
            return None
    
    def calculate_risk(self, count: Count1Min) -> float:
        """Calculate risk score for the count."""
        try:
            # Get camera metadata for lat/lon
            camera_meta = self.get_camera_meta(count.camera_id)
            if not camera_meta:
                logger.warning(f"No camera meta found for {count.camera_id}, using default location")
                cam_lat, cam_lon = 0.0, 0.0
                city = count.city
            else:
                cam_lat, cam_lon = camera_meta["lat"], camera_meta["lon"]
                city = camera_meta["city"]
            
            # Get historical volumes (car + bus + truck only)
            historical_volumes = self.get_historical_volumes(count.camera_id)
            
            # Get nearby incidents within radius
            near_incidents = self.get_recent_incidents_near(cam_lat, cam_lon)
            
            # Get recent weather for the city
            weather = self.get_recent_weather(city)
            
            # Calculate current volume (car + bus + truck only)
            current_volume = count.car + count.bus + count.truck
            
            # Calculate risk using comprehensive risk function
            risk_factors = calculate_comprehensive_risk(
                camera_id=count.camera_id,
                camera_lat=cam_lat,
                camera_lon=cam_lon,
                current_volume=current_volume,
                historical_volumes=historical_volumes,
                incidents=near_incidents,
                weather=weather
            )
            
            risk = risk_factors.calculate_risk()
            
            # Log concise risk summary
            rain_val = weather.get('rain') if weather else 'NA'
            logger.info(f"risk cam={count.camera_id} vol={current_volume} inc={len(near_incidents)} rain={rain_val} => risk={risk:.2f}")
            
            return risk
            
        except Exception as e:
            logger.error(f"Failed to calculate risk: {e}")
            return 0.0
    
    def store_count(self, count: Count1Min):
        """Store count in database."""
        try:
            with self.db_engine.connect() as conn:
                conn.execute(text("""
                    INSERT INTO counts_1min (ts, city, camera_id, car, bus, truck, bike, person)
                    VALUES (:ts, :city, :camera_id, :car, :bus, :truck, :bike, :person)
                    ON CONFLICT (ts, camera_id) DO UPDATE SET
                        car = EXCLUDED.car,
                        bus = EXCLUDED.bus,
                        truck = EXCLUDED.truck,
                        bike = EXCLUDED.bike,
                        person = EXCLUDED.person
                """), count.dict())
                
                conn.commit()
                logger.debug(f"Stored count for {count.camera_id} at {count.ts}")
                
        except Exception as e:
            logger.error(f"Failed to store count: {e}")
    
    def store_prediction(self, count: Count1Min, risk: float):
        """Store risk prediction in database."""
        try:
            prediction = Prediction(
                ts=count.ts,
                city=count.city,
                camera_id=count.camera_id,
                horizon_min=0,  # Nowcast
                volume_pred=count.total_vehicles,
                volume_ci_low=count.total_vehicles * 0.8,
                volume_ci_high=count.total_vehicles * 1.2,
                risk=risk
            )
            
            with self.db_engine.connect() as conn:
                conn.execute(text("""
                    INSERT INTO predictions (ts, city, camera_id, horizon_min, volume_pred, volume_ci_low, volume_ci_high, risk)
                    VALUES (:ts, :city, :camera_id, :horizon_min, :volume_pred, :volume_ci_low, :volume_ci_high, :risk)
                """), prediction.dict())
                
                conn.commit()
                logger.debug(f"Stored prediction for {count.camera_id}")
                
        except Exception as e:
            logger.error(f"Failed to store prediction: {e}")
    
    def flush_buffer(self):
        """Flush aggregated counts from buffer."""
        current_time = utcnow()
        
        # Process all complete minute buckets
        for (camera_id, minute_bucket), detections in list(self.detection_buffer.items()):
            # Only process buckets that are at least 1 minute old
            if current_time - minute_bucket >= timedelta(minutes=1):
                # Aggregate detections
                count = self.aggregate_detections(detections)
                
                if count:
                    # Calculate risk
                    risk = self.calculate_risk(count)
                    
                    # Store in database
                    self.store_count(count)
                    self.store_prediction(count, risk)
                    
                    # Send to Kafka with proper key encoding
                    safe_send(
                        self.producer,
                        'counts_1min',
                        count.dict(),
                        key=count.camera_id.encode()
                    )
                    
                    # Log with vehicle count (car + bus + truck only)
                    vehicle_count = count.car + count.bus + count.truck
                    logger.info(f"Flushed {len(detections)} detections for {camera_id} at {minute_bucket}: {vehicle_count} vehicles, risk={risk:.2f}")
                
                # Remove from buffer
                del self.detection_buffer[(camera_id, minute_bucket)]
    
    def process_detection(self, detection_data: Dict[str, Any]):
        """Process a single detection."""
        try:
            detection = CVDetection(**detection_data)
            self.add_detection(detection)
            
            # Check if we need to flush
            current_time = utcnow()
            if current_time - self.last_flush >= timedelta(minutes=1):
                self.flush_buffer()
                self.last_flush = current_time
                
        except Exception as e:
            logger.error(f"Error processing detection: {e}")

    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully."""
        logger.info(f"Received signal {signum}, shutting down gracefully...")
        self.stop()

    def stop(self):
        """Stop the aggregator gracefully."""
        try:
            logger.info("Stopping aggregator...")
            # Flush any remaining data
            self.flush_buffer()
            # Close consumer and producer
            if hasattr(self, 'consumer'):
                self.consumer.close()
            if hasattr(self, 'producer'):
                self.producer.close()
            logger.info("Aggregator stopped successfully")
        except Exception as e:
            logger.error(f"Error during shutdown: {e}")
    
    def run(self):
        """Main aggregator loop."""
        logger.info("Starting aggregator")
        
        for message in self.consumer:
            try:
                detection_data = message.value
                self.process_detection(detection_data)
                
                # Commit offset
                safe_commit(self.consumer)
                
            except Exception as e:
                logger.error(f"Error processing message: {e}")
                continue


def main():
    """Main entry point."""
    logger.info("Starting aggregator service")
    
    aggregator = None
    try:
        aggregator = Aggregator()
        aggregator.run()
    except KeyboardInterrupt:
        logger.info("Aggregator stopped by user")
    except Exception as e:
        logger.error(f"Aggregator failed: {e}")
        raise
    finally:
        if aggregator:
            aggregator.stop()


if __name__ == "__main__":
    main()
