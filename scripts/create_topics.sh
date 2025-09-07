#!/usr/bin/env bash
set -euo pipefail
BS="${KAFKA_BROKERS:-kafka:9092}"
create() { /opt/bitnami/kafka/bin/kafka-topics.sh --bootstrap-server "$BS" --create --if-not-exists --topic "$1" --partitions "${2:-3}" --replication-factor "${3:-1}" || true; }
create camera_frames 6 1
create cv_detections 6 1
create counts_1min 3 1
create incidents_raw 3 1
create weather_now 3 1
echo "topics ready"
