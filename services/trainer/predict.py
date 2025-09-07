"""
Prediction utilities for traffic volume forecasting.
"""
import os
import sys
import pickle
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Any, Tuple, Optional
from loguru import logger
import sys
sys.path.append('/app')

from sqlalchemy import create_engine, text


class TrafficForecastPredictor:
    """Predictor for traffic volume forecasting."""
    
    def __init__(self):
        self.db_engine = self.get_db_connection()
        self.model_data = self.load_model()
        
        if self.model_data:
            self.model = self.model_data['model']
            self.feature_columns = self.model_data['feature_columns']
            logger.info("Traffic forecast predictor initialized")
        else:
            self.model = None
            self.feature_columns = []
            logger.warning("No trained model available")
    
    def get_db_connection(self):
        """Create database connection."""
        db_url = f"postgresql://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}@{os.getenv('POSTGRES_HOST')}:{os.getenv('POSTGRES_PORT')}/{os.getenv('POSTGRES_DB')}"
        return create_engine(db_url)
    
    def load_model(self) -> Optional[Dict[str, Any]]:
        """Load trained model."""
        try:
            model_path = '/app/models/forecast.pkl'
            
            if not os.path.exists(model_path):
                logger.warning("No trained model found")
                return None
            
            with open(model_path, 'rb') as f:
                model_data = pickle.load(f)
            
            logger.info(f"Loaded model trained at {model_data.get('trained_at', 'unknown')}")
            return model_data
            
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            return None
    
    def get_latest_counts(self, camera_id: str, minutes: int = 20) -> pd.DataFrame:
        """Get latest count data for a camera."""
        try:
            cutoff_time = datetime.now() - timedelta(minutes=minutes)
            
            with self.db_engine.connect() as conn:
                query = text("""
                    SELECT ts, car, bus, truck, bike, person, total_vehicles
                    FROM counts_1min 
                    WHERE camera_id = :camera_id AND ts >= :cutoff_time
                    ORDER BY ts DESC
                    LIMIT :limit
                """)
                
                df = pd.read_sql(query, conn, params={
                    'camera_id': camera_id,
                    'cutoff_time': cutoff_time,
                    'limit': minutes
                })
                
                return df.sort_values('ts').reset_index(drop=True)
                
        except Exception as e:
            logger.error(f"Failed to get latest counts: {e}")
            return pd.DataFrame()
    
    def get_latest_weather(self) -> Dict[str, Any]:
        """Get latest weather data."""
        try:
            with self.db_engine.connect() as conn:
                query = text("""
                    SELECT rain, wind_speed, visibility, temperature, humidity
                    FROM weather 
                    ORDER BY ts DESC
                    LIMIT 1
                """)
                
                result = conn.execute(query).fetchone()
                
                if result:
                    return {
                        'rain': result[0] or 0.0,
                        'wind_speed': result[1] or 0.0,
                        'visibility': result[2] or 10000.0,
                        'temperature': result[3] or 20.0,
                        'humidity': result[4] or 50.0
                    }
                else:
                    return {
                        'rain': 0.0,
                        'wind_speed': 0.0,
                        'visibility': 10000.0,
                        'temperature': 20.0,
                        'humidity': 50.0
                    }
                    
        except Exception as e:
            logger.error(f"Failed to get latest weather: {e}")
            return {
                'rain': 0.0,
                'wind_speed': 0.0,
                'visibility': 10000.0,
                'temperature': 20.0,
                'humidity': 50.0
            }
    
    def create_prediction_features(self, counts_df: pd.DataFrame, weather_data: Dict[str, Any]) -> np.ndarray:
        """Create features for prediction."""
        try:
            if len(counts_df) < 5:
                logger.warning("Insufficient count data for prediction")
                return None
            
            # Get latest volume
            latest_volume = counts_df['total_vehicles'].iloc[-1]
            
            # Create lag features
            features = {}
            
            # Lag features (t-1 to t-5)
            for lag in range(1, 6):
                if len(counts_df) >= lag:
                    features[f'volume_t_minus_{lag}'] = counts_df['total_vehicles'].iloc[-lag]
                else:
                    features[f'volume_t_minus_{lag}'] = latest_volume
            
            # Rolling statistics
            if len(counts_df) >= 5:
                features['volume_rolling_mean_5'] = counts_df['total_vehicles'].tail(5).mean()
                features['volume_rolling_std_5'] = counts_df['total_vehicles'].tail(5).std()
                features['volume_rolling_max_5'] = counts_df['total_vehicles'].tail(5).max()
            else:
                features['volume_rolling_mean_5'] = latest_volume
                features['volume_rolling_std_5'] = 0.0
                features['volume_rolling_max_5'] = latest_volume
            
            # Time features
            now = datetime.now()
            features['hour'] = now.hour
            features['day_of_week'] = now.weekday()
            features['is_weekend'] = 1 if now.weekday() >= 5 else 0
            features['is_morning_rush'] = 1 if 7 <= now.hour <= 9 else 0
            features['is_evening_rush'] = 1 if 17 <= now.hour <= 19 else 0
            
            # Weather features
            features['rain'] = weather_data['rain']
            features['wind_speed'] = weather_data['wind_speed']
            features['visibility'] = weather_data['visibility']
            features['temperature'] = weather_data['temperature']
            features['humidity'] = weather_data['humidity']
            
            # Incident features (simplified)
            features['nearby_incidents_15min'] = 0
            
            # Convert to numpy array in correct order
            feature_array = np.array([features.get(col, 0.0) for col in self.feature_columns])
            
            return feature_array.reshape(1, -1)
            
        except Exception as e:
            logger.error(f"Failed to create prediction features: {e}")
            return None
    
    def predict_volume(self, camera_id: str, horizon_minutes: int = 15) -> Dict[str, Any]:
        """
        Predict traffic volume for a camera.
        
        Args:
            camera_id: Camera identifier
            horizon_minutes: Prediction horizon in minutes
            
        Returns:
            Prediction results
        """
        try:
            if not self.model:
                return {
                    'error': 'No trained model available',
                    'predictions': []
                }
            
            # Get latest data
            counts_df = self.get_latest_counts(camera_id)
            weather_data = self.get_latest_weather()
            
            if counts_df.empty:
                return {
                    'error': 'No count data available',
                    'predictions': []
                }
            
            # Create features
            features = self.create_prediction_features(counts_df, weather_data)
            
            if features is None:
                return {
                    'error': 'Failed to create features',
                    'predictions': []
                }
            
            # Make prediction
            prediction = self.model.predict(features)[0]
            
            # Calculate confidence interval (simplified)
            # In production, use proper uncertainty quantification
            std_error = max(1.0, prediction * 0.2)  # 20% error estimate
            ci_low = max(0, prediction - 1.96 * std_error)
            ci_high = prediction + 1.96 * std_error
            
            # Create prediction results
            predictions = []
            for i, minutes in enumerate([5, 10, 15]):
                if minutes <= horizon_minutes:
                    # Simple scaling for different horizons
                    scale_factor = 1.0 + (minutes - 15) * 0.05  # Slight adjustment
                    pred = prediction * scale_factor
                    ci_low_scaled = ci_low * scale_factor
                    ci_high_scaled = ci_high * scale_factor
                    
                    predictions.append({
                        'horizon_minutes': minutes,
                        'volume_pred': float(pred),
                        'volume_ci_low': float(ci_low_scaled),
                        'volume_ci_high': float(ci_high_scaled),
                        'risk': min(1.0, max(0.0, (pred - 10) / 20))  # Simple risk calculation
                    })
            
            return {
                'camera_id': camera_id,
                'predictions': predictions,
                'current_volume': int(counts_df['total_vehicles'].iloc[-1]),
                'predicted_at': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Prediction failed: {e}")
            return {
                'error': str(e),
                'predictions': []
            }


def predict_traffic_volume(camera_id: str, horizon_minutes: int = 15) -> Dict[str, Any]:
    """Convenience function for traffic volume prediction."""
    predictor = TrafficForecastPredictor()
    return predictor.predict_volume(camera_id, horizon_minutes)


if __name__ == "__main__":
    # Test prediction
    predictor = TrafficForecastPredictor()
    result = predictor.predict_volume('cam_1', 15)
    print(result)
