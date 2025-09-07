"""
Camera producer service that fetches images from traffic cameras and sends them to Kafka.
"""
import json
import base64
import time
import os
import requests
from datetime import datetime
from typing import List, Dict, Any, Optional
from loguru import logger
import sys
sys.path.append('/app')

from libs.kafka_utils import get_producer, safe_send, create_topics_if_not_exist
from libs.schemas import CameraFrame


class CameraProducer:
    """Producer for camera frame data."""
    
    def __init__(self):
        self.producer = get_producer()
        self.cameras = self.load_cameras()
        self.poll_interval = int(os.getenv('CAMERA_POLL_SECONDS', '10'))
        self.city_name = os.getenv('CITY_NAME', 'nyc')
        
        # Create Kafka topics
        topics = ['camera_frames', 'cv_detections', 'counts_1min', 'incidents_raw', 'incidents_parsed', 'weather_now']
        create_topics_if_not_exist(self.producer, topics)
        
        logger.info(f"Camera producer initialized with {len(self.cameras)} cameras")
    
    def load_cameras(self) -> List[Dict[str, Any]]:
        """Load camera configuration from JSON file."""
        try:
            with open('/app/data/seed/cameras.json', 'r') as f:
                cameras = json.load(f)
            logger.info(f"Loaded {len(cameras)} cameras from configuration")
            return cameras
        except Exception as e:
            logger.error(f"Failed to load cameras: {e}")
            return []
    
    def fetch_camera_image(self, camera: Dict[str, Any]) -> Optional[str]:
        """
        Fetch image from camera URL and return base64 encoded string.
        
        Args:
            camera: Camera configuration dictionary
            
        Returns:
            Base64 encoded image string or None if failed
        """
        url = camera.get('url')
        if not url or 'REPLACE_WITH' in url:
            logger.warning(f"Camera {camera['camera_id']} has placeholder URL, skipping")
            return None
        
        try:
            response = requests.get(url, timeout=3, stream=True)
            response.raise_for_status()
            
            # Read image data
            image_data = response.content
            
            # Encode to base64
            b64_image = base64.b64encode(image_data).decode('utf-8')
            
            logger.debug(f"Fetched image from {camera['camera_id']}, size: {len(image_data)} bytes")
            return b64_image
            
        except requests.exceptions.RequestException as e:
            logger.warning(f"Failed to fetch image from {camera['camera_id']}: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error fetching image from {camera['camera_id']}: {e}")
            return None
    
    def create_camera_frame(self, camera: Dict[str, Any], image_b64: str) -> CameraFrame:
        """Create CameraFrame object from camera data and image."""
        return CameraFrame(
            ts=datetime.now(),
            city=self.city_name,
            camera_id=camera['camera_id'],
            lat=camera['lat'],
            lon=camera['lon'],
            jpg_b64=image_b64,
            url=camera.get('url')
        )
    
    def process_camera(self, camera: Dict[str, Any]) -> bool:
        """
        Process a single camera: fetch image and send to Kafka.
        
        Args:
            camera: Camera configuration
            
        Returns:
            True if successful, False otherwise
        """
        # Fetch image
        image_b64 = self.fetch_camera_image(camera)
        if not image_b64:
            return False
        
        # Create frame object
        frame = self.create_camera_frame(camera, image_b64)
        
        # Send to Kafka
        success = safe_send(
            self.producer,
            'camera_frames',
            frame.dict(),
            key=camera['camera_id']
        )
        
        if success:
            logger.debug(f"Sent frame for camera {camera['camera_id']}")
        else:
            logger.error(f"Failed to send frame for camera {camera['camera_id']}")
        
        return success
    
    def run(self):
        """Main producer loop."""
        logger.info(f"Starting camera producer with {self.poll_interval}s interval")
        
        while True:
            start_time = time.time()
            processed = 0
            
            # Process all cameras
            for camera in self.cameras:
                if self.process_camera(camera):
                    processed += 1
            
            logger.info(f"Processed {processed}/{len(self.cameras)} cameras")
            
            # Sleep until next interval
            elapsed = time.time() - start_time
            sleep_time = max(0, self.poll_interval - elapsed)
            time.sleep(sleep_time)


def main():
    """Main entry point."""
    logger.info("Starting camera producer service")
    
    try:
        producer = CameraProducer()
        producer.run()
    except KeyboardInterrupt:
        logger.info("Camera producer stopped by user")
    except Exception as e:
        logger.error(f"Camera producer failed: {e}")
        raise


if __name__ == "__main__":
    main()
