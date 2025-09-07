"""
Computer Vision worker that processes camera frames with YOLOv8 and sends detections to Kafka.
"""
import base64
import yaml
import cv2
import numpy as np
import os
import sys
from datetime import datetime
from typing import Dict, Any, List
from loguru import logger
from ultralytics import YOLO
import sys
sys.path.append('/app')

from libs.kafka_utils import get_consumer, get_producer, safe_send, safe_commit
from libs.schemas import CameraFrame, CVDetection


class CVWorker:
    """Computer Vision worker for vehicle detection."""
    
    def __init__(self):
        self.model = None
        self.class_mapping = self.load_class_mapping()
        self.confidence_threshold = 0.5
        self.consumer = get_consumer('camera_frames', 'cv_worker_group')
        self.producer = get_producer()
        
        logger.info("CV Worker initialized")
    
    def load_class_mapping(self) -> Dict[int, str]:
        """Load YOLO class mapping from configuration."""
        try:
            with open('/app/services/cv_worker/yolo.yaml', 'r') as f:
                config = yaml.safe_load(f)
            
            self.confidence_threshold = config.get('confidence_threshold', 0.5)
            vehicle_categories = config.get('vehicle_categories', {})
            
            # Create reverse mapping from COCO class IDs to our categories
            class_mapping = {}
            for category, class_ids in vehicle_categories.items():
                for class_id in class_ids:
                    class_mapping[class_id] = category
            
            logger.info(f"Loaded class mapping: {class_mapping}")
            return class_mapping
            
        except Exception as e:
            logger.error(f"Failed to load class mapping: {e}")
            # Fallback mapping
            return {
                0: 'person',
                1: 'bike', 
                2: 'car',
                3: 'car',
                5: 'bus',
                7: 'truck'
            }
    
    def load_model(self):
        """Load YOLOv8 model."""
        try:
            # Download and load YOLOv8s model
            self.model = YOLO('yolov8s.pt')
            logger.info("YOLOv8s model loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load YOLOv8 model: {e}")
            raise
    
    def decode_image(self, b64_image: str) -> np.ndarray:
        """Decode base64 image to OpenCV format."""
        try:
            # Decode base64
            image_data = base64.b64decode(b64_image)
            
            # Convert to numpy array
            nparr = np.frombuffer(image_data, np.uint8)
            
            # Decode image
            image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if image is None:
                raise ValueError("Failed to decode image")
            
            return image
            
        except Exception as e:
            logger.error(f"Failed to decode image: {e}")
            raise
    
    def count_detections(self, results) -> Dict[str, int]:
        """Count detections by category."""
        counts = {'car': 0, 'bus': 0, 'truck': 0, 'bike': 0, 'person': 0}
        
        if results and len(results) > 0:
            result = results[0]  # YOLO returns list of results
            
            if result.boxes is not None:
                for box in result.boxes:
                    # Get class ID and confidence
                    class_id = int(box.cls[0])
                    confidence = float(box.conf[0])
                    
                    # Filter by confidence
                    if confidence < self.confidence_threshold:
                        continue
                    
                    # Map to our categories
                    category = self.class_mapping.get(class_id)
                    if category and category in counts:
                        counts[category] += 1
        
        return counts
    
    def process_frame(self, frame_data: Dict[str, Any]) -> bool:
        """
        Process a camera frame and send detections to Kafka.
        
        Args:
            frame_data: Camera frame data from Kafka
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Parse frame data
            frame = CameraFrame(**frame_data)
            
            # Decode image
            image = self.decode_image(frame.jpg_b64)
            
            # Run YOLO detection
            results = self.model(image)
            
            # Count detections
            counts = self.count_detections(results)
            
            # Create detection object
            detection = CVDetection(
                ts=frame.ts,
                city=frame.city,
                camera_id=frame.camera_id,
                car=counts['car'],
                bus=counts['bus'],
                truck=counts['truck'],
                bike=counts['bike'],
                person=counts['person']
            )
            
            # Send to Kafka
            success = safe_send(
                self.producer,
                'cv_detections',
                detection.dict(),
                key=frame.camera_id
            )
            
            if success:
                logger.debug(f"Processed frame for {frame.camera_id}: {counts}")
            else:
                logger.error(f"Failed to send detection for {frame.camera_id}")
            
            return success
            
        except Exception as e:
            logger.error(f"Error processing frame: {e}")
            return False
    
    def run(self):
        """Main worker loop."""
        logger.info("Starting CV worker")
        
        # Load model
        self.load_model()
        
        # Process messages
        for message in self.consumer:
            try:
                frame_data = message.value
                self.process_frame(frame_data)
                
                # Commit offset
                safe_commit(self.consumer)
                
            except Exception as e:
                logger.error(f"Error processing message: {e}")
                continue


def main():
    """Main entry point."""
    logger.info("Starting CV worker service")
    
    try:
        worker = CVWorker()
        worker.run()
    except KeyboardInterrupt:
        logger.info("CV worker stopped by user")
    except Exception as e:
        logger.error(f"CV worker failed: {e}")
        raise


if __name__ == "__main__":
    main()
