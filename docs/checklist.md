# Complete Setup Checklist

## Prerequisites

- [ ] Docker and Docker Compose installed
- [ ] Python 3.11+ installed (for local development)
- [ ] Git installed
- [ ] At least 4GB RAM available
- [ ] At least 10GB disk space available

## Environment Setup

### 1. Clone and Configure

- [ ] Clone the repository
- [ ] Copy `.env.example` to `.env`
- [ ] Update `.env` with your configuration:
  - [ ] Set `MAPBOX_TOKEN` (required for UI)
  - [ ] Verify `DATA_ROOT` path exists
  - [ ] Verify `COLLISIONS_CSV_PATH` points to NYC collisions CSV
  - [ ] Review other settings as needed

### 2. Data Preparation

- [ ] Download NYC collisions CSV:
  ```bash
  curl -o "data/Motor_Vehicle_Collisions_-_Crashes.csv" "https://data.cityofnewyork.us/api/views/h9gi-nx95/rows.csv?accessType=DOWNLOAD"
  ```
- [ ] Verify image dataset exists at `DATA_ROOT` path
- [ ] Ensure image dataset has camera subdirectories

## Database Setup

### 3. Initialize Database

- [ ] Start TimescaleDB:
  ```bash
  docker compose up -d timescaledb
  ```
- [ ] Wait for database to be ready (check logs)
- [ ] Initialize schema:
  ```bash
  make db-init
  ```
- [ ] Verify TimescaleDB extension is installed:
  ```bash
  psql "postgresql://traf:change-me@localhost:5432/traf" -c "\dx"
  ```

### 4. Verify Database Schema

- [ ] Check hypertables are created:
  ```bash
  psql "postgresql://traf:change-me@localhost:5432/traf" -c "SELECT * FROM timescaledb_information.hypertables;"
  ```
- [ ] Verify tables exist:
  ```bash
  psql "postgresql://traf:change-me@localhost:5432/traf" -c "\dt"
  ```

## Kafka Setup

### 5. Initialize Kafka

- [ ] Start Kafka:
  ```bash
  docker compose up -d kafka
  ```
- [ ] Wait for Kafka to be ready (check logs)
- [ ] Create topics:
  ```bash
  make topics
  ```
- [ ] Verify topics are created:
  ```bash
  docker exec -it city-traffic-safety-mvp-kafka-1 /opt/bitnami/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --list
  ```

### 6. Verify Kafka Topics

Expected topics:
- [ ] `camera_frames` (6 partitions)
- [ ] `cv_detections` (6 partitions)
- [ ] `counts_1min` (3 partitions)
- [ ] `incidents_raw` (3 partitions)
- [ ] `weather_now` (3 partitions)

## Data Loading

### 7. Load Historical Data

- [ ] Load collisions data:
  ```bash
  make load-collisions
  ```
- [ ] Verify incidents are loaded:
  ```bash
  psql "postgresql://traf:change-me@localhost:5432/traf" -c "SELECT COUNT(*) FROM incidents;"
  ```

- [ ] Load weather data:
  ```bash
  make weather-backfill
  ```
- [ ] Verify weather data is loaded:
  ```bash
  psql "postgresql://traf:change-me@localhost:5432/traf" -c "SELECT COUNT(*) FROM weather_now;"
  ```

### 8. Verify Data Quality

- [ ] Check incidents data:
  ```bash
  psql "postgresql://traf:change-me@localhost:5432/traf" -c "SELECT ts, city, type, severity FROM incidents LIMIT 5;"
  ```
- [ ] Check weather data:
  ```bash
  psql "postgresql://traf:change-me@localhost:5432/traf" -c "SELECT ts, city, rain, wind, visibility FROM weather_now LIMIT 5;"
  ```

## Service Startup

### 9. Start Core Services

- [ ] Start replay producer:
  ```bash
  docker compose up -d replay_producer
  ```
- [ ] Start CV worker:
  ```bash
  docker compose up -d cv_worker
  ```
- [ ] Start aggregator:
  ```bash
  docker compose up -d aggregator
  ```

### 10. Verify Data Flow

- [ ] Check camera frames are being produced:
  ```bash
  docker compose logs replay_producer | tail -10
  ```
- [ ] Check CV detections are being generated:
  ```bash
  docker compose logs cv_worker | tail -10
  ```
- [ ] Check counts are being aggregated:
  ```bash
  docker compose logs aggregator | tail -10
  ```

### 11. Verify Database Writes

- [ ] Check counts are being written:
  ```bash
  psql "postgresql://traf:change-me@localhost:5432/traf" -c "SELECT COUNT(*) FROM counts_1min;"
  ```
- [ ] Check predictions are being written:
  ```bash
  psql "postgresql://traf:change-me@localhost:5432/traf" -c "SELECT COUNT(*) FROM predictions;"
  ```

## API and UI

### 12. Start API Service

- [ ] Start API:
  ```bash
  docker compose up -d api
  ```
- [ ] Verify API health:
  ```bash
  curl http://localhost:8000/health
  ```
- [ ] Test API endpoints:
  ```bash
  curl http://localhost:8000/cameras
  curl http://localhost:8000/counts
  curl http://localhost:8000/incidents
  ```

### 13. Start UI Service

- [ ] Start UI:
  ```bash
  docker compose up -d ui
  ```
- [ ] Verify UI is accessible:
  ```bash
  curl -I http://localhost:8501
  ```
- [ ] Open browser and navigate to: http://localhost:8501

### 14. Verify UI Functionality

- [ ] Map loads with Mapbox
- [ ] Camera markers are displayed
- [ ] Risk heatmap is visible
- [ ] WebSocket connection is established
- [ ] Real-time updates are working

## Complete System Test

### 15. End-to-End Validation

- [ ] Run complete validation script:
  ```bash
  python scripts/validate_data.py
  ```
- [ ] Check all services are running:
  ```bash
  docker compose ps
  ```
- [ ] Monitor system logs:
  ```bash
  make logs
  ```

### 16. Performance Verification

- [ ] Check memory usage:
  ```bash
  docker stats --no-stream
  ```
- [ ] Check disk usage:
  ```bash
  docker system df
  ```
- [ ] Verify no errors in logs:
  ```bash
  docker compose logs | grep -i error
  ```

## Troubleshooting

### Common Issues

- [ ] **Database connection fails**:
  - Check TimescaleDB is running: `docker compose ps timescaledb`
  - Check connection string in `.env`
  - Verify database is ready: `docker compose logs timescaledb`

- [ ] **Kafka topics not created**:
  - Check Kafka is running: `docker compose ps kafka`
  - Wait for Kafka to be ready: `docker compose logs kafka`
  - Manually create topics: `make topics`

- [ ] **No camera data**:
  - Check `DATA_ROOT` path exists and contains camera subdirectories
  - Verify replay producer is running: `docker compose logs replay_producer`
  - Check camera frames topic: `docker exec -it city-traffic-safety-mvp-kafka-1 /opt/bitnami/kafka/bin/kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic camera_frames --from-beginning --max-messages 1`

- [ ] **No CV detections**:
  - Check CV worker is running: `docker compose logs cv_worker`
  - Verify YOLO model is downloaded
  - Check CV detections topic: `docker exec -it city-traffic-safety-mvp-kafka-1 /opt/bitnami/kafka/bin/kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic cv_detections --from-beginning --max-messages 1`

- [ ] **No aggregated counts**:
  - Check aggregator is running: `docker compose logs aggregator`
  - Verify database connection
  - Check counts_1min topic: `docker exec -it city-traffic-safety-mvp-kafka-1 /opt/bitnami/kafka/bin/kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic counts_1min --from-beginning --max-messages 1`

- [ ] **UI not loading**:
  - Check Mapbox token is set in `.env`
  - Verify API is running: `curl http://localhost:8000/health`
  - Check UI logs: `docker compose logs ui`

### Health Checks

- [ ] **Database health**:
  ```bash
  psql "postgresql://traf:change-me@localhost:5432/traf" -c "SELECT 1;"
  ```

- [ ] **Kafka health**:
  ```bash
  docker exec -it city-traffic-safety-mvp-kafka-1 /opt/bitnami/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --list
  ```

- [ ] **API health**:
  ```bash
  curl http://localhost:8000/health
  ```

- [ ] **UI health**:
  ```bash
  curl -I http://localhost:8501
  ```

## Success Criteria

The system is successfully running when:

- [ ] All Docker containers are running without errors
- [ ] Database contains data in all tables
- [ ] Kafka topics are receiving messages
- [ ] API endpoints return valid responses
- [ ] UI loads and displays map with camera markers
- [ ] Real-time data updates are visible in the UI
- [ ] No critical errors in service logs

## Next Steps

Once the system is running:

- [ ] Monitor system performance
- [ ] Set up log aggregation (optional)
- [ ] Configure monitoring and alerting (optional)
- [ ] Plan for production deployment
- [ ] Consider scaling strategies
- [ ] Implement backup procedures

## Support

If you encounter issues:

1. Check the troubleshooting section above
2. Review service logs: `docker compose logs [service_name]`
3. Verify all prerequisites are met
4. Check the validation documentation: `docs/validation.md`
5. Review the complete documentation in the `docs/` directory
