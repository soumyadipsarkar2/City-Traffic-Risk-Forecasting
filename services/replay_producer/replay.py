"""
Replay producer service that reads historical camera feed data and replays it in real-time.
"""
import json
import base64
import time
import os
import glob
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from loguru import logger
import sys
sys.path.append('/app')

from libs.kafka_utils import get_producer, safe_send, create_topics_if_not_exist
from libs.schemas import CameraFrame


class ReplayProducer:
    """Producer for replaying historical camera feed data."""
    
    def __init__(self):
        self.producer = get_producer()
        self.data_root = os.getenv('DATA_ROOT', '/app/data/2018-9-18_2018-9-20')
        self.replay_rate = int(os.getenv('REPLAY_RATE_SEC', '3'))  # seconds per frame
        self.replay_loop = int(os.getenv('REPLAY_LOOP', '1'))  # number of loops
        self.replay_sort = os.getenv('REPLAY_SORT', 'mtime')  # name or mtime
        self.city_name = os.getenv('CITY_DEFAULT', 'nyc')
        
        # Create Kafka topics
        topics = ['camera_frames', 'cv_detections', 'counts_1min', 'incidents_raw', 'incidents_parsed', 'weather_now']
        create_topics_if_not_exist(self.producer, topics)
        
        # Load camera locations
        self.camera_locations = self.load_camera_locations()
        
        logger.info(f"Replay producer initialized with data root: {self.data_root}")
        logger.info(f"Replay rate: {self.replay_rate}s per frame, Loop: {self.replay_loop}x")
    
    def load_camera_locations(self) -> Dict[str, Dict[str, Any]]:
        """Load camera locations from the directory structure."""
        locations = {}
        
        # Scan the data directory for camera locations
        for date_dir in ['2018-9-18', '2018-9-19', '2018-9-20']:
            date_path = os.path.join(self.data_root, date_dir)
            if os.path.exists(date_path):
                for location_dir in os.listdir(date_path):
                    location_path = os.path.join(date_path, location_dir)
                    if os.path.isdir(location_path):
                        # Create camera ID from location name
                        camera_id = location_dir.replace(' ', '_').replace(',', '').replace('(', '').replace(')', '').lower()
                        
                        # Generate approximate coordinates (you can update these with real coordinates)
                        lat = 42.0 + (hash(camera_id) % 1000) / 10000  # Approximate Chicago area
                        lon = -87.8 + (hash(camera_id) % 1000) / 10000
                        
                        locations[camera_id] = {
                            'camera_id': camera_id,
                            'location_name': location_dir,
                            'lat': lat,
                            'lon': lon,
                            'date_path': date_path
                        }
        
        logger.info(f"Found {len(locations)} camera locations")
        return locations
    
    def get_image_files_for_date(self, date_path: str, location_name: str) -> List[str]:
        """Get all image files for a specific date and location, sorted by time."""
        location_path = os.path.join(date_path, location_name)
        if not os.path.exists(location_path):
            return []
        
        # Get all jpg files
        pattern = os.path.join(location_path, "*.jpg")
        files = glob.glob(pattern)
        
        if self.replay_sort == 'name':
            files.sort()
        else:  # mtime
            files.sort(key=os.path.getmtime)
        
        return files
    
    def parse_timestamp_from_filename(self, filename: str) -> datetime:
        """Parse timestamp from filename like '2018-9-18-14-30.jpg'."""
        try:
            basename = os.path.basename(filename)
            name_part = basename.replace('.jpg', '')
            parts = name_part.split('-')
            
            if len(parts) >= 5:
                year, month, day, hour, minute = parts[:5]
                return datetime(int(year), int(month), int(day), int(hour), int(minute))
        except Exception as e:
            logger.warning(f"Failed to parse timestamp from {filename}: {e}")
        
        # Fallback to file modification time
        return datetime.fromtimestamp(os.path.getmtime(filename))
    
    def read_image_file(self, filepath: str) -> Optional[str]:
        """Read image file and return base64 encoded string."""
        try:
            with open(filepath, 'rb') as f:
                image_data = f.read()
            
            # Encode to base64
            b64_image = base64.b64encode(image_data).decode('utf-8')
            
            logger.debug(f"Read image from {filepath}, size: {len(image_data)} bytes")
            return b64_image
            
        except Exception as e:
            logger.error(f"Failed to read image from {filepath}: {e}")
            return None
    
    def create_camera_frame(self, camera_info: Dict[str, Any], image_b64: str, timestamp: datetime) -> CameraFrame:
        """Create CameraFrame object from camera data and image."""
        return CameraFrame(
            ts=timestamp,
            city=self.city_name,
            camera_id=camera_info['camera_id'],
            lat=camera_info['lat'],
            lon=camera_info['lon'],
            jpg_b64=image_b64,
            url=f"file://{camera_info['location_name']}"
        )
    
    def replay_date(self, date_path: str) -> int:
        """Replay all images for a specific date."""
        logger.info(f"Starting replay for date: {os.path.basename(date_path)}")
        
        total_frames = 0
        
        # Process each camera location
        for camera_id, camera_info in self.camera_locations.items():
            location_name = camera_info['location_name']
            image_files = self.get_image_files_for_date(date_path, location_name)
            
            if not image_files:
                logger.warning(f"No images found for {location_name}")
                continue
            
            logger.info(f"Processing {len(image_files)} images for {location_name}")
            
            # Process each image file
            for image_file in image_files:
                # Read image
                image_b64 = self.read_image_file(image_file)
                if not image_b64:
                    continue
                
                # Parse timestamp
                timestamp = self.parse_timestamp_from_filename(image_file)
                
                # Create frame object
                frame = self.create_camera_frame(camera_info, image_b64, timestamp)
                
                # Send to Kafka
                success = safe_send(
                    self.producer,
                    'camera_frames',
                    frame.model_dump(),
                    key=camera_id
                )
                
                if success:
                    total_frames += 1
                    logger.debug(f"Sent frame for {camera_id} at {timestamp}")
                else:
                    logger.error(f"Failed to send frame for {camera_id}")
                
                # Sleep for replay rate
                time.sleep(self.replay_rate)
        
        logger.info(f"Completed replay for {os.path.basename(date_path)}: {total_frames} frames")
        return total_frames
    
    def run(self):
        """Main replay loop."""
        logger.info("Starting camera feed replay")
        
        # Get all date directories
        date_dirs = []
        for date_name in ['2018-9-18', '2018-9-19', '2018-9-20']:
            date_path = os.path.join(self.data_root, date_name)
            if os.path.exists(date_path):
                date_dirs.append(date_path)
        
        if not date_dirs:
            logger.error(f"No date directories found in {self.data_root}")
            return
        
        logger.info(f"Found {len(date_dirs)} date directories to replay")
        
        total_frames = 0
        loop_count = 0
        
        while loop_count < self.replay_loop:
            loop_count += 1
            logger.info(f"Starting replay loop {loop_count}/{self.replay_loop}")
            
            # Replay each date
            for date_path in date_dirs:
                frames = self.replay_date(date_path)
                total_frames += frames
            
            logger.info(f"Completed loop {loop_count}: {total_frames} total frames")
        
        logger.info(f"Replay completed: {total_frames} frames processed")


def main():
    """Main entry point."""
    logger.info("Starting camera feed replay service")
    
    try:
        producer = ReplayProducer()
        producer.run()
    except KeyboardInterrupt:
        logger.info("Replay producer stopped by user")
    except Exception as e:
        logger.error(f"Replay producer failed: {e}")
        raise


if __name__ == "__main__":
    main()