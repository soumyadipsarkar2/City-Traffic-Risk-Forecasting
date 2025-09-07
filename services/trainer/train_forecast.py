"""
LightGBM trainer for traffic volume forecasting.
"""
import os
import sys
import pickle
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Any, Tuple
from loguru import logger
import lightgbm as lgb
from sklearn.metrics import mean_absolute_error, mean_squared_error
import sys
sys.path.append('/app')

from sqlalchemy import create_engine, text


class TrafficForecastTrainer:
    """Trainer for traffic volume forecasting model."""
    
    def __init__(self):
        self.db_engine = self.get_db_connection()
        self.model = None
        self.feature_columns = []
        self.target_column = 'volume_t_plus_15'
        
        logger.info("Traffic forecast trainer initialized")
    
    def get_db_connection(self):
        """Create database connection."""
        db_url = f"postgresql://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}@{os.getenv('POSTGRES_HOST')}:{os.getenv('POSTGRES_PORT')}/{os.getenv('POSTGRES_DB')}"
        return create_engine(db_url)
    
    def load_training_data(self, hours: int = 24) -> pd.DataFrame:
        """Load training data from database."""
        try:
            cutoff_time = datetime.now() - timedelta(hours=hours)
            
            with self.db_engine.connect() as conn:
                # Load counts data
                counts_query = text("""
                    SELECT ts, camera_id, car, bus, truck, bike, person, total_vehicles
                    FROM counts_1min 
                    WHERE ts >= :cutoff_time
                    ORDER BY camera_id, ts
                """)
                
                counts_df = pd.read_sql(counts_query, conn, params={'cutoff_time': cutoff_time})
                
                # Load weather data
                weather_query = text("""
                    SELECT ts, lat, lon, rain, wind_speed, visibility, temperature, humidity
                    FROM weather 
                    WHERE ts >= :cutoff_time
                    ORDER BY ts
                """)
                
                weather_df = pd.read_sql(weather_query, conn, params={'cutoff_time': cutoff_time})
                
                # Load incidents data
                incidents_query = text("""
                    SELECT ts, lat, lon, type, severity
                    FROM incidents 
                    WHERE ts >= :cutoff_time
                    ORDER BY ts
                """)
                
                incidents_df = pd.read_sql(incidents_query, conn, params={'cutoff_time': cutoff_time})
                
                logger.info(f"Loaded {len(counts_df)} counts, {len(weather_df)} weather, {len(incidents_df)} incidents")
                
                return counts_df, weather_df, incidents_df
                
        except Exception as e:
            logger.error(f"Failed to load training data: {e}")
            raise
    
    def create_features(self, counts_df: pd.DataFrame, weather_df: pd.DataFrame, incidents_df: pd.DataFrame) -> pd.DataFrame:
        """Create features for training."""
        try:
            features_list = []
            
            # Process each camera separately
            for camera_id in counts_df['camera_id'].unique():
                camera_counts = counts_df[counts_df['camera_id'] == camera_id].copy()
                camera_counts = camera_counts.sort_values('ts').reset_index(drop=True)
                
                if len(camera_counts) < 20:  # Need minimum data
                    continue
                
                # Create lag features
                for lag in range(1, 6):  # t-1 to t-5
                    camera_counts[f'volume_t_minus_{lag}'] = camera_counts['total_vehicles'].shift(lag)
                
                # Rolling statistics
                camera_counts['volume_rolling_mean_5'] = camera_counts['total_vehicles'].rolling(5).mean()
                camera_counts['volume_rolling_std_5'] = camera_counts['total_vehicles'].rolling(5).std()
                camera_counts['volume_rolling_max_5'] = camera_counts['total_vehicles'].rolling(5).max()
                
                # Time features
                camera_counts['hour'] = camera_counts['ts'].dt.hour
                camera_counts['day_of_week'] = camera_counts['ts'].dt.dayofweek
                camera_counts['is_weekend'] = (camera_counts['day_of_week'] >= 5).astype(int)
                
                # Rush hour indicators
                camera_counts['is_morning_rush'] = ((camera_counts['hour'] >= 7) & (camera_counts['hour'] <= 9)).astype(int)
                camera_counts['is_evening_rush'] = ((camera_counts['hour'] >= 17) & (camera_counts['hour'] <= 19)).astype(int)
                
                # Target variable (volume 15 minutes ahead)
                camera_counts['volume_t_plus_15'] = camera_counts['total_vehicles'].shift(-15)
                
                # Add weather features (simplified - use latest weather)
                if not weather_df.empty:
                    latest_weather = weather_df.iloc[-1]
                    camera_counts['rain'] = latest_weather['rain']
                    camera_counts['wind_speed'] = latest_weather['wind_speed']
                    camera_counts['visibility'] = latest_weather['visibility']
                    camera_counts['temperature'] = latest_weather['temperature'] or 20.0
                    camera_counts['humidity'] = latest_weather['humidity'] or 50.0
                else:
                    camera_counts['rain'] = 0.0
                    camera_counts['wind_speed'] = 0.0
                    camera_counts['visibility'] = 10000.0
                    camera_counts['temperature'] = 20.0
                    camera_counts['humidity'] = 50.0
                
                # Add incident features (count nearby incidents in last 15 minutes)
                camera_counts['nearby_incidents_15min'] = 0  # Simplified for MVP
                
                features_list.append(camera_counts)
            
            if not features_list:
                raise ValueError("No features created - insufficient data")
            
            # Combine all camera features
            features_df = pd.concat(features_list, ignore_index=True)
            
            # Remove rows with NaN values
            features_df = features_df.dropna()
            
            logger.info(f"Created features dataset with {len(features_df)} rows")
            return features_df
            
        except Exception as e:
            logger.error(f"Failed to create features: {e}")
            raise
    
    def train_model(self, features_df: pd.DataFrame) -> lgb.LGBMRegressor:
        """Train LightGBM model."""
        try:
            # Define feature columns
            feature_columns = [
                'volume_t_minus_1', 'volume_t_minus_2', 'volume_t_minus_3', 'volume_t_minus_4', 'volume_t_minus_5',
                'volume_rolling_mean_5', 'volume_rolling_std_5', 'volume_rolling_max_5',
                'hour', 'day_of_week', 'is_weekend', 'is_morning_rush', 'is_evening_rush',
                'rain', 'wind_speed', 'visibility', 'temperature', 'humidity', 'nearby_incidents_15min'
            ]
            
            # Filter to available columns
            available_features = [col for col in feature_columns if col in features_df.columns]
            self.feature_columns = available_features
            
            X = features_df[available_features]
            y = features_df[self.target_column]
            
            # Split data (simple time-based split)
            split_idx = int(len(X) * 0.8)
            X_train, X_val = X[:split_idx], X[split_idx:]
            y_train, y_val = y[:split_idx], y[split_idx:]
            
            # Train model
            model = lgb.LGBMRegressor(
                n_estimators=100,
                max_depth=6,
                learning_rate=0.1,
                random_state=42,
                verbose=-1
            )
            
            model.fit(
                X_train, y_train,
                eval_set=[(X_val, y_val)],
                eval_metric='mae',
                callbacks=[lgb.early_stopping(10), lgb.log_evaluation(0)]
            )
            
            # Evaluate model
            y_pred = model.predict(X_val)
            mae = mean_absolute_error(y_val, y_pred)
            rmse = np.sqrt(mean_squared_error(y_val, y_pred))
            
            logger.info(f"Model trained - MAE: {mae:.2f}, RMSE: {rmse:.2f}")
            
            return model
            
        except Exception as e:
            logger.error(f"Failed to train model: {e}")
            raise
    
    def save_model(self, model: lgb.LGBMRegressor):
        """Save trained model."""
        try:
            os.makedirs('/app/models', exist_ok=True)
            
            model_data = {
                'model': model,
                'feature_columns': self.feature_columns,
                'target_column': self.target_column,
                'trained_at': datetime.now()
            }
            
            with open('/app/models/forecast.pkl', 'wb') as f:
                pickle.dump(model_data, f)
            
            logger.info("Model saved to /app/models/forecast.pkl")
            
        except Exception as e:
            logger.error(f"Failed to save model: {e}")
            raise
    
    def train(self):
        """Main training pipeline."""
        try:
            logger.info("Starting model training")
            
            # Load data
            counts_df, weather_df, incidents_df = self.load_training_data()
            
            # Create features
            features_df = self.create_features(counts_df, weather_df, incidents_df)
            
            if len(features_df) < 50:
                logger.warning(f"Insufficient training data: {len(features_df)} rows")
                return
            
            # Train model
            model = self.train_model(features_df)
            
            # Save model
            self.save_model(model)
            
            logger.info("Model training completed successfully")
            
        except Exception as e:
            logger.error(f"Training failed: {e}")
            raise


def main():
    """Main entry point."""
    logger.info("Starting traffic forecast trainer")
    
    try:
        trainer = TrafficForecastTrainer()
        trainer.train()
    except Exception as e:
        logger.error(f"Trainer failed: {e}")
        raise


if __name__ == "__main__":
    main()
