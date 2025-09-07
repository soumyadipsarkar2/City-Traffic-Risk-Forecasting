-- Enable TimescaleDB extension
CREATE EXTENSION IF NOT EXISTS timescaledb;

-- Camera metadata table
CREATE TABLE IF NOT EXISTS camera_meta (
  camera_id TEXT PRIMARY KEY,
  city TEXT,
  label TEXT,
  lat DOUBLE PRECISION,
  lon DOUBLE PRECISION
);

-- 1-minute aggregated counts table
CREATE TABLE IF NOT EXISTS counts_1min (
  ts TIMESTAMPTZ NOT NULL,
  city TEXT NOT NULL,
  camera_id TEXT NOT NULL,
  car INT, bus INT, truck INT, bike INT, person INT,
  PRIMARY KEY (ts, camera_id)
);
SELECT create_hypertable('counts_1min','ts', if_not_exists => TRUE);

-- Incidents table
CREATE TABLE IF NOT EXISTS incidents (
  ts TIMESTAMPTZ NOT NULL,
  city TEXT,
  lat DOUBLE PRECISION, lon DOUBLE PRECISION,
  type TEXT, severity TEXT, source TEXT, text TEXT
);
SELECT create_hypertable('incidents','ts', if_not_exists => TRUE);

-- Predictions table
CREATE TABLE IF NOT EXISTS predictions (
  ts TIMESTAMPTZ NOT NULL,
  city TEXT NOT NULL,
  camera_id TEXT NOT NULL,
  horizon_min INT NOT NULL,
  volume_pred DOUBLE PRECISION,
  volume_ci_low DOUBLE PRECISION,
  volume_ci_high DOUBLE PRECISION,
  risk DOUBLE PRECISION,
  PRIMARY KEY (ts, camera_id, horizon_min)
);
SELECT create_hypertable('predictions','ts', if_not_exists => TRUE);

-- Weather data table
CREATE TABLE IF NOT EXISTS weather_now (
  ts TIMESTAMPTZ NOT NULL,
  city TEXT NOT NULL,
  rain DOUBLE PRECISION,
  wind DOUBLE PRECISION,
  visibility DOUBLE PRECISION
);
SELECT create_hypertable('weather_now','ts', if_not_exists => TRUE);

-- Create indexes for efficient queries
CREATE INDEX IF NOT EXISTS idx_counts_cam_ts ON counts_1min (camera_id, ts DESC);
CREATE INDEX IF NOT EXISTS idx_incidents_ts ON incidents (ts DESC);
CREATE INDEX IF NOT EXISTS idx_weather_city_ts ON weather_now (city, ts DESC);

-- Insert sample camera data
INSERT INTO camera_meta (camera_id, city, lat, lon, label) VALUES
  ('cam_1', 'nyc', 40.7589, -73.9851, 'Times Square'),
  ('cam_2', 'nyc', 40.7505, -73.9934, 'Penn Station'),
  ('cam_3', 'nyc', 40.7614, -73.9776, 'Central Park South')
ON CONFLICT (camera_id) DO NOTHING;
