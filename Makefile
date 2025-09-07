.PHONY: up down logs db-init topics load-collisions weather-backfill run test clean

# Default target
up:
	docker compose up -d

down:
	docker compose down -v

logs:
	@if [ -n "$(API)" ]; then \
		docker compose logs -f api; \
	elif [ -n "$(UI)" ]; then \
		docker compose logs -f ui; \
	elif [ -n "$(REPLAY)" ]; then \
		docker compose logs -f replay_producer; \
	elif [ -n "$(CV)" ]; then \
		docker compose logs -f cv_worker; \
	elif [ -n "$(AGG)" ]; then \
		docker compose logs -f aggregator; \
	elif [ -n "$(INCIDENTS)" ]; then \
		docker compose logs -f incidents_loader; \
	elif [ -n "$(WEATHER)" ]; then \
		docker compose logs -f weather_loader; \
	else \
		docker compose logs -f; \
	fi

# Database initialization
db-init:
	@echo "Initializing database..."
	@docker compose up -d timescaledb
	@sleep 10
	@docker compose exec timescaledb psql -U traf -d traf -f /docker-entrypoint-initdb.d/init_db.sql || \
		docker compose exec timescaledb psql -U traf -d traf -c "CREATE EXTENSION IF NOT EXISTS timescaledb;"
	@echo "Database initialized!"

# Create Kafka topics
topics:
	@echo "Creating Kafka topics..."
	@docker compose up -d kafka
	@sleep 15
	@docker compose exec kafka /opt/bitnami/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --create --if-not-exists --topic camera_frames --partitions 6 --replication-factor 1 || true
	@docker compose exec kafka /opt/bitnami/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --create --if-not-exists --topic cv_detections --partitions 6 --replication-factor 1 || true
	@docker compose exec kafka /opt/bitnami/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --create --if-not-exists --topic counts_1min --partitions 3 --replication-factor 1 || true
	@docker compose exec kafka /opt/bitnami/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --create --if-not-exists --topic incidents_raw --partitions 3 --replication-factor 1 || true
	@docker compose exec kafka /opt/bitnami/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --create --if-not-exists --topic weather_now --partitions 3 --replication-factor 1 || true
	@echo "Kafka topics created!"

# Load collisions data
load-collisions:
	@echo "Loading collisions data..."
	@docker compose up incidents_loader
	@echo "Collisions data loaded!"

# Weather backfill
weather-backfill:
	@echo "Backfilling weather data..."
	@docker compose up weather_loader
	@echo "Weather data backfilled!"

# Run the complete system
run:
	@echo "Starting complete system..."
	@make db-init
	@make topics
	@make load-collisions
	@make weather-backfill
	@docker compose up -d replay_producer cv_worker aggregator api ui
	@echo "System started! Access UI at http://localhost:8501"

test:
	@echo "Running tests..."
	@docker compose run --rm api python -m pytest tests/ -v

clean:
	@echo "Cleaning up..."
	@docker compose down -v
	@docker system prune -f

# Development helpers
dev-up:
	@echo "Starting development environment..."
	@docker compose up -d timescaledb kafka
	@sleep 15
	@docker compose up -d api ui
	@echo "Development services started."

status:
	@echo "Service status:"
	@docker compose ps

restart-api:
	@docker compose restart api

restart-ui:
	@docker compose restart ui
