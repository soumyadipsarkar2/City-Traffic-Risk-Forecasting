# TimescaleDB Configuration

## Overview

TimescaleDB is a PostgreSQL extension that adds time-series capabilities to the database. It's optimized for storing and querying time-series data like traffic counts, incidents, and weather data.

## Installation

### Docker (Recommended)

```yaml
services:
  timescaledb:
    image: timescale/timescaledb:latest-pg14
    environment:
      POSTGRES_DB: traf
      POSTGRES_USER: traf
      POSTGRES_PASSWORD: change-me
      TIMESCALEDB_TELEMETRY: "off"
    ports: ["5432:5432"]
    volumes: ["tsdata:/var/lib/postgresql/data"]
```

### Manual Installation

```bash
# Ubuntu/Debian
sudo apt-get install timescaledb-2-postgresql-14

# macOS
brew install timescaledb

# Enable extension
sudo -u postgres psql -c "CREATE EXTENSION IF NOT EXISTS timescaledb;"
```

## Database Schema

### Enable Extension

```sql
CREATE EXTENSION IF NOT EXISTS timescaledb;
```

### Create Hypertables

Hypertables are TimescaleDB's core feature for time-series data. They automatically partition data by time.

```sql
-- Camera metadata (regular table)
CREATE TABLE camera_meta (
  camera_id TEXT PRIMARY KEY,
  city TEXT,
  label TEXT,
  lat DOUBLE PRECISION,
  lon DOUBLE PRECISION
);

-- 1-minute traffic counts (hypertable)
CREATE TABLE counts_1min (
  ts TIMESTAMPTZ NOT NULL,
  city TEXT NOT NULL,
  camera_id TEXT NOT NULL,
  car INT, bus INT, truck INT, bike INT, person INT,
  PRIMARY KEY (ts, camera_id)
);
SELECT create_hypertable('counts_1min','ts', if_not_exists => TRUE);

-- Incidents (hypertable)
CREATE TABLE incidents (
  ts TIMESTAMPTZ NOT NULL,
  city TEXT,
  lat DOUBLE PRECISION, lon DOUBLE PRECISION,
  type TEXT, severity TEXT, source TEXT, text TEXT
);
SELECT create_hypertable('incidents','ts', if_not_exists => TRUE);

-- Predictions (hypertable)
CREATE TABLE predictions (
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

-- Weather data (hypertable)
CREATE TABLE weather_now (
  ts TIMESTAMPTZ NOT NULL,
  city TEXT NOT NULL,
  rain DOUBLE PRECISION,
  wind DOUBLE PRECISION,
  visibility DOUBLE PRECISION
);
SELECT create_hypertable('weather_now','ts', if_not_exists => TRUE);
```

### Create Indexes

```sql
-- Performance indexes
CREATE INDEX IF NOT EXISTS idx_counts_cam_ts ON counts_1min (camera_id, ts DESC);
CREATE INDEX IF NOT EXISTS idx_incidents_ts ON incidents (ts DESC);
CREATE INDEX IF NOT EXISTS idx_weather_city_ts ON weather_now (city, ts DESC);
```

## Connection Strings

### Local Development

```bash
# Docker Compose
postgresql://traf:change-me@timescaledb:5432/traf

# Local connection
postgresql://traf:change-me@localhost:5432/traf
```

### Production

```bash
# With SSL
postgresql://traf:change-me@prod-host:5432/traf?sslmode=require

# Connection pooling
postgresql://traf:change-me@prod-host:5432/traf?sslmode=require&pool_size=20
```

## Configuration

### Environment Variables

```bash
POSTGRES_HOST=timescaledb
POSTGRES_PORT=5432
POSTGRES_DB=traf
POSTGRES_USER=traf
POSTGRES_PASSWORD=change-me
```

### Performance Tuning

```sql
-- Increase shared buffers
ALTER SYSTEM SET shared_buffers = '256MB';

-- Increase work memory
ALTER SYSTEM SET work_mem = '4MB';

-- Enable query planning
ALTER SYSTEM SET random_page_cost = 1.1;

-- Reload configuration
SELECT pg_reload_conf();
```

## Data Retention

### Automatic Data Retention

```sql
-- Keep counts data for 1 year
SELECT add_retention_policy('counts_1min', INTERVAL '1 year');

-- Keep incidents for 2 years
SELECT add_retention_policy('incidents', INTERVAL '2 years');

-- Keep weather data for 6 months
SELECT add_retention_policy('weather_now', INTERVAL '6 months');
```

### Manual Cleanup

```sql
-- Delete old data
DELETE FROM counts_1min WHERE ts < NOW() - INTERVAL '1 year';
DELETE FROM incidents WHERE ts < NOW() - INTERVAL '2 years';
DELETE FROM weather_now WHERE ts < NOW() - INTERVAL '6 months';
```

## Compression

Enable compression for older data:

```sql
-- Enable compression for counts_1min
ALTER TABLE counts_1min SET (timescaledb.compress, timescaledb.compress_segmentby = 'camera_id');

-- Add compression policy (compress data older than 7 days)
SELECT add_compression_policy('counts_1min', INTERVAL '7 days');
```

## Monitoring

### Check Hypertables

```sql
-- List all hypertables
SELECT * FROM timescaledb_information.hypertables;

-- Check chunk information
SELECT * FROM timescaledb_information.chunks;

-- Check compression status
SELECT * FROM timescaledb_information.compression_settings;
```

### Performance Queries

```sql
-- Check table sizes
SELECT 
  schemaname,
  tablename,
  pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as size
FROM pg_tables 
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;

-- Check slow queries
SELECT query, mean_time, calls 
FROM pg_stat_statements 
ORDER BY mean_time DESC 
LIMIT 10;
```

## Backup and Recovery

### Backup

```bash
# Full database backup
pg_dump -h timescaledb -U traf -d traf > backup.sql

# Schema only
pg_dump -h timescaledb -U traf -d traf --schema-only > schema.sql

# Data only
pg_dump -h timescaledb -U traf -d traf --data-only > data.sql
```

### Restore

```bash
# Restore from backup
psql -h timescaledb -U traf -d traf < backup.sql
```

## Troubleshooting

### Common Issues

1. **Extension not found**:
   ```sql
   CREATE EXTENSION IF NOT EXISTS timescaledb;
   ```

2. **Hypertable creation fails**:
   ```sql
   -- Check if table exists
   \dt counts_1min
   
   -- Drop and recreate if needed
   DROP TABLE IF EXISTS counts_1min CASCADE;
   ```

3. **Performance issues**:
   ```sql
   -- Check for missing indexes
   EXPLAIN ANALYZE SELECT * FROM counts_1min WHERE camera_id = 'cam_1' ORDER BY ts DESC LIMIT 100;
   ```

### Health Checks

```sql
-- Check TimescaleDB version
SELECT * FROM timescaledb_information.timescaledb_version;

-- Check extension status
SELECT * FROM pg_extension WHERE extname = 'timescaledb';

-- Check hypertable status
SELECT * FROM timescaledb_information.hypertables;
```

## Production Considerations

### Scaling

- **Horizontal scaling**: Use multiple TimescaleDB instances with read replicas
- **Partitioning**: Hypertables automatically partition by time
- **Connection pooling**: Use PgBouncer for connection management

### Security

- **SSL/TLS**: Always use encrypted connections in production
- **Authentication**: Use strong passwords and consider certificate authentication
- **Network**: Restrict database access to application servers only

### Monitoring

- **Prometheus**: Use postgres_exporter for metrics
- **Grafana**: Create dashboards for TimescaleDB metrics
- **Alerting**: Set up alerts for disk space, connection limits, and slow queries
