"""
Simple weather worker that writes to weather_now table for risk calculation.
"""
import os
import sys
import time
import requests
from datetime import datetime, timezone
from typing import Dict, Any, Optional
from loguru import logger
import sys
sys.path.append('/app')

from sqlalchemy import create_engine, text


class WeatherNowWorker:
    """Worker for maintaining weather_now table."""
    
    def __init__(self):
        self.db_engine = self.get_db_connection()
        self.poll_interval = int(os.getenv('WEATHER_POLL_MINUTES', '10')) * 60
        self.city_name = os.getenv('CITY_NAME', 'nyc')
        
        logger.info(f"WeatherNow worker initialized for {self.city_name}")
    
    def get_db_connection(self):
        """Create database connection."""
        db_url = f"postgresql://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}@{os.getenv('POSTGRES_HOST')}:{os.getenv('POSTGRES_PORT')}/{os.getenv('POSTGRES_DB')}"
        return create_engine(db_url)
    
    def fetch_weather_from_api(self) -> Optional[Dict[str, Any]]:
        """Fetch weather from Open-Meteo API."""
        try:
            # Use NYC coordinates as default
            lat, lon = 40.7589, -73.9851
            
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
                logger.warning("No current weather data from API")
                return None
                
        except Exception as e:
            logger.error(f"Failed to fetch weather from API: {e}")
            return None
    
    def store_weather(self, weather_data: Dict[str, Any]):
        """Store weather data in database."""
        try:
            with self.db_engine.connect() as conn:
                conn.execute(text("""
                    INSERT INTO weather (ts, city, lat, lon, rain, wind_speed, visibility, temperature, humidity)
                    VALUES (:ts, :city, :lat, :lon, :rain, :wind_speed, :visibility, :temperature, :humidity)
                """), {
                    'ts': datetime.now(timezone.utc),
                    'city': self.city_name,
                    'lat': 40.7589,  # Default NYC coordinates
                    'lon': -73.9851,
                    'rain': weather_data.get('rain', 0.0),
                    'wind_speed': weather_data.get('wind_speed', 0.0),
                    'visibility': weather_data.get('visibility', 10000.0),
                    'temperature': weather_data.get('temperature'),
                    'humidity': weather_data.get('humidity')
                })
                
                conn.commit()
                logger.info(f"Stored weather for {self.city_name}: rain={weather_data.get('rain', 0.0)}mm, wind={weather_data.get('wind_speed', 0.0)}m/s")
                
        except Exception as e:
            logger.error(f"Failed to store weather: {e}")
    
    def run(self):
        """Main worker loop."""
        logger.info(f"Starting weather now worker with {self.poll_interval}s interval")
        
        while True:
            try:
                # Try to fetch from API first
                weather_data = self.fetch_weather_from_api()
                
                if weather_data:
                    self.store_weather(weather_data)
                else:
                    # Fallback to dummy data
                    logger.warning("Using dummy weather data")
                    self.store_weather({
                        'rain': 0.0,
                        'wind_speed': 5.0,
                        'visibility': 10000.0,
                        'temperature': 20.0,
                        'humidity': 50.0
                    })
                
                logger.info(f"Waiting {self.poll_interval} seconds before next weather update")
                time.sleep(self.poll_interval)
                
            except KeyboardInterrupt:
                logger.info("Weather now worker stopped by user")
                break
            except Exception as e:
                logger.error(f"Error in weather now worker: {e}")
                time.sleep(60)  # Wait before retrying


def main():
    """Main entry point."""
    logger.info("Starting weather now worker service")
    
    try:
        worker = WeatherNowWorker()
        worker.run()
    except KeyboardInterrupt:
        logger.info("Weather now worker stopped by user")
    except Exception as e:
        logger.error(f"Weather now worker failed: {e}")
        raise


if __name__ == "__main__":
    main()
