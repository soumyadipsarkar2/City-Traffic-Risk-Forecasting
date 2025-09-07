"""
Weather worker that fetches weather data from Open-Meteo API and sends to Kafka.
"""
import os
import sys
import time
import requests
from datetime import datetime
from typing import List, Dict, Any, Optional
from loguru import logger
import sys
sys.path.append('/app')

from libs.kafka_utils import get_producer, safe_send
from libs.schemas import WeatherNow


class WeatherWorker:
    """Worker for fetching weather data."""
    
    def __init__(self):
        self.producer = get_producer()
        self.poll_interval = int(os.getenv('WEATHER_POLL_MINUTES', '10')) * 60  # Convert to seconds
        self.cameras = self.load_cameras()
        
        logger.info(f"Weather worker initialized with {len(self.cameras)} cameras")
    
    def load_cameras(self) -> List[Dict[str, Any]]:
        """Load camera locations for weather queries."""
        try:
            import json
            with open('/app/data/seed/cameras.json', 'r') as f:
                cameras = json.load(f)
            return cameras
        except Exception as e:
            logger.error(f"Failed to load cameras: {e}")
            return []
    
    def fetch_weather(self, lat: float, lon: float) -> Optional[Dict[str, Any]]:
        """
        Fetch weather data from Open-Meteo API.
        
        Args:
            lat: Latitude
            lon: Longitude
            
        Returns:
            Weather data dictionary or None if failed
        """
        try:
            # Open-Meteo API endpoint
            url = "https://api.open-meteo.com/v1/forecast"
            
            params = {
                'latitude': lat,
                'longitude': lon,
                'current': 'rain,wind_speed,visibility,temperature_2m,relative_humidity_2m',
                'timezone': 'auto'
            }
            
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            if 'current' in data:
                current = data['current']
                return {
                    'rain': current.get('rain', 0.0),
                    'wind_speed': current.get('wind_speed', 0.0),
                    'visibility': current.get('visibility', 10000.0),
                    'temperature': current.get('temperature_2m'),
                    'humidity': current.get('relative_humidity_2m')
                }
            else:
                logger.warning(f"No current weather data for {lat}, {lon}")
                return None
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to fetch weather for {lat}, {lon}: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error fetching weather: {e}")
            return None
    
    def create_weather_event(self, camera: Dict[str, Any], weather_data: Dict[str, Any]) -> WeatherNow:
        """Create WeatherNow object from camera and weather data."""
        return WeatherNow(
            ts=datetime.now(),
            city=camera['city'],
            lat=camera['lat'],
            lon=camera['lon'],
            rain=weather_data.get('rain', 0.0),
            wind_speed=weather_data.get('wind_speed', 0.0),
            visibility=weather_data.get('visibility', 10000.0),
            temperature=weather_data.get('temperature'),
            humidity=weather_data.get('humidity')
        )
    
    def emit_weather(self, camera: Dict[str, Any]):
        """Fetch and emit weather data for a camera."""
        try:
            # Fetch weather data
            weather_data = self.fetch_weather(camera['lat'], camera['lon'])
            
            if weather_data:
                # Create weather event
                weather_event = self.create_weather_event(camera, weather_data)
                
                # Send to Kafka
                success = safe_send(
                    self.producer,
                    'weather_now',
                    weather_event.dict(),
                    key=f"{camera['city']}_{camera['camera_id']}"
                )
                
                if success:
                    logger.info(f"Emitted weather for {camera['camera_id']}: "
                              f"rain={weather_event.rain}mm, "
                              f"wind={weather_event.wind_speed}m/s, "
                              f"visibility={weather_event.visibility}m")
                else:
                    logger.error(f"Failed to emit weather for {camera['camera_id']}")
            else:
                logger.warning(f"No weather data available for {camera['camera_id']}")
                
        except Exception as e:
            logger.error(f"Error emitting weather for {camera['camera_id']}: {e}")
    
    def process_all_cameras(self):
        """Process weather for all cameras."""
        logger.info(f"Processing weather for {len(self.cameras)} cameras")
        
        for camera in self.cameras:
            self.emit_weather(camera)
            time.sleep(1)  # Small delay between requests to be respectful
    
    def run(self):
        """Main worker loop."""
        logger.info(f"Starting weather worker with {self.poll_interval}s interval")
        
        while True:
            try:
                self.process_all_cameras()
                
                logger.info(f"Waiting {self.poll_interval} seconds before next weather update")
                time.sleep(self.poll_interval)
                
            except KeyboardInterrupt:
                logger.info("Weather worker stopped by user")
                break
            except Exception as e:
                logger.error(f"Error in weather worker: {e}")
                time.sleep(60)  # Wait before retrying


def main():
    """Main entry point."""
    logger.info("Starting weather worker service")
    
    try:
        worker = WeatherWorker()
        worker.run()
    except KeyboardInterrupt:
        logger.info("Weather worker stopped by user")
    except Exception as e:
        logger.error(f"Weather worker failed: {e}")
        raise


if __name__ == "__main__":
    main()
