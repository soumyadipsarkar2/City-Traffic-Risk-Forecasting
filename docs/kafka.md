# Kafka Setup and Configuration

## Overview

Apache Kafka is used for real-time message streaming between services. This setup uses Kafka with KRaft (Kafka Raft) mode, eliminating the need for Zookeeper.

## Docker Configuration

### Single Node Setup

```yaml
services:
  kafka:
    image: bitnami/kafka:3.7
    environment:
      - KAFKA_ENABLE_KRAFT=yes
      - KAFKA_CFG_NODE_ID=1
      - KAFKA_CFG_PROCESS_ROLES=controller,broker
      - KAFKA_CFG_CONTROLLER_QUORUM_VOTERS=1@kafka:9093
      - KAFKA_CFG_LISTENERS=PLAINTEXT://:9092,CONTROLLER://:9093
      - KAFKA_CFG_ADVERTISED_LISTENERS=PLAINTEXT://kafka:9092
      - KAFKA_CFG_AUTO_CREATE_TOPICS_ENABLE=false
    ports: ["9092:9092"]
```

### Multi-Broker Setup (Production)

```yaml
services:
  kafka-1:
    image: bitnami/kafka:3.7
    environment:
      - KAFKA_ENABLE_KRAFT=yes
      - KAFKA_CFG_NODE_ID=1
      - KAFKA_CFG_PROCESS_ROLES=controller,broker
      - KAFKA_CFG_CONTROLLER_QUORUM_VOTERS=1@kafka-1:9093,2@kafka-2:9093,3@kafka-3:9093
      - KAFKA_CFG_LISTENERS=PLAINTEXT://:9092,CONTROLLER://:9093
      - KAFKA_CFG_ADVERTISED_LISTENERS=PLAINTEXT://kafka-1:9092
      - KAFKA_CFG_AUTO_CREATE_TOPICS_ENABLE=false
    ports: ["9092:9092"]

  kafka-2:
    image: bitnami/kafka:3.7
    environment:
      - KAFKA_ENABLE_KRAFT=yes
      - KAFKA_CFG_NODE_ID=2
      - KAFKA_CFG_PROCESS_ROLES=controller,broker
      - KAFKA_CFG_CONTROLLER_QUORUM_VOTERS=1@kafka-1:9093,2@kafka-2:9093,3@kafka-3:9093
      - KAFKA_CFG_LISTENERS=PLAINTEXT://:9092,CONTROLLER://:9093
      - KAFKA_CFG_ADVERTISED_LISTENERS=PLAINTEXT://kafka-2:9092
      - KAFKA_CFG_AUTO_CREATE_TOPICS_ENABLE=false
    ports: ["9093:9092"]

  kafka-3:
    image: bitnami/kafka:3.7
    environment:
      - KAFKA_ENABLE_KRAFT=yes
      - KAFKA_CFG_NODE_ID=3
      - KAFKA_CFG_PROCESS_ROLES=controller,broker
      - KAFKA_CFG_CONTROLLER_QUORUM_VOTERS=1@kafka-1:9093,2@kafka-2:9093,3@kafka-3:9093
      - KAFKA_CFG_LISTENERS=PLAINTEXT://:9092,CONTROLLER://:9093
      - KAFKA_CFG_ADVERTISED_LISTENERS=PLAINTEXT://kafka-3:9092
      - KAFKA_CFG_AUTO_CREATE_TOPICS_ENABLE=false
    ports: ["9094:9092"]
```

## Topic Configuration

### Required Topics

```bash
# Create topics with appropriate partitions and replication
kafka-topics.sh --bootstrap-server kafka:9092 --create --if-not-exists --topic camera_frames --partitions 6 --replication-factor 1
kafka-topics.sh --bootstrap-server kafka:9092 --create --if-not-exists --topic cv_detections --partitions 6 --replication-factor 1
kafka-topics.sh --bootstrap-server kafka:9092 --create --if-not-exists --topic counts_1min --partitions 3 --replication-factor 1
kafka-topics.sh --bootstrap-server kafka:9092 --create --if-not-exists --topic incidents_raw --partitions 3 --replication-factor 1
kafka-topics.sh --bootstrap-server kafka:9092 --create --if-not-exists --topic weather_now --partitions 3 --replication-factor 1
```

### Topic Details

| Topic | Partitions | Replication | Purpose |
|-------|------------|-------------|---------|
| `camera_frames` | 6 | 1 | Raw camera images from replay producer |
| `cv_detections` | 6 | 1 | YOLO detection results |
| `counts_1min` | 3 | 1 | Aggregated 1-minute traffic counts |
| `incidents_raw` | 3 | 1 | Raw incident data from CSV loader |
| `weather_now` | 3 | 1 | Current weather data |

### Production Topic Settings

For production with multiple brokers (RF=3):

```bash
# High-throughput topics
kafka-topics.sh --bootstrap-server kafka:9092 --create --if-not-exists --topic camera_frames --partitions 12 --replication-factor 3
kafka-topics.sh --bootstrap-server kafka:9092 --create --if-not-exists --topic cv_detections --partitions 12 --replication-factor 3

# Standard topics
kafka-topics.sh --bootstrap-server kafka:9092 --create --if-not-exists --topic counts_1min --partitions 6 --replication-factor 3
kafka-topics.sh --bootstrap-server kafka:9092 --create --if-not-exists --topic incidents_raw --partitions 6 --replication-factor 3
kafka-topics.sh --bootstrap-server kafka:9092 --create --if-not-exists --topic weather_now --partitions 6 --replication-factor 3
```

## Producer Configuration

### Recommended Settings

```python
# Python Kafka producer configuration
producer = KafkaProducer(
    bootstrap_servers=['kafka:9092'],
    value_serializer=lambda v: json.dumps(v).encode('utf-8'),
    key_serializer=lambda k: k.encode('utf-8') if k else None,
    
    # Reliability settings
    acks='all',                    # Wait for all replicas to acknowledge
    retries=3,                     # Retry failed sends
    retry_backoff_ms=100,          # Backoff between retries
    
    # Performance settings
    linger_ms=50,                  # Batch messages for 50ms
    batch_size=16384,              # 16KB batch size
    compression_type='snappy',     # Compress messages
    
    # Timeout settings
    request_timeout_ms=30000,      # 30 second timeout
    delivery_timeout_ms=120000,    # 2 minute delivery timeout
)
```

### Key Settings Explained

- **`acks='all'`**: Ensures message durability by waiting for all replicas
- **`linger_ms=50`**: Batches messages for better throughput
- **`compression_type='snappy'`**: Reduces network overhead
- **`retries=3`**: Handles temporary failures

## Consumer Configuration

### Recommended Settings

```python
# Python Kafka consumer configuration
consumer = KafkaConsumer(
    'topic_name',
    bootstrap_servers=['kafka:9092'],
    value_deserializer=lambda m: json.loads(m.decode('utf-8')),
    key_deserializer=lambda k: k.decode('utf-8') if k else None,
    
    # Consumer group settings
    group_id='my_consumer_group',
    auto_offset_reset='latest',    # Start from latest if no committed offset
    
    # Performance settings
    fetch_min_bytes=1,             # Don't wait for more data
    fetch_max_wait_ms=500,         # Max wait time for fetch
    max_partition_fetch_bytes=1048576,  # 1MB per partition
    
    # Commit settings
    enable_auto_commit=True,       # Auto-commit offsets
    auto_commit_interval_ms=1000,  # Commit every second
    
    # Session settings
    session_timeout_ms=30000,      # 30 second session timeout
    heartbeat_interval_ms=3000,    # 3 second heartbeat
)
```

## Monitoring and Management

### List Topics

```bash
# List all topics
kafka-topics.sh --bootstrap-server kafka:9092 --list

# Describe topic details
kafka-topics.sh --bootstrap-server kafka:9092 --describe --topic camera_frames
```

### Consumer Groups

```bash
# List consumer groups
kafka-consumer-groups.sh --bootstrap-server kafka:9092 --list

# Describe consumer group
kafka-consumer-groups.sh --bootstrap-server kafka:9092 --describe --group my_consumer_group
```

### Message Inspection

```bash
# Consume messages from topic
kafka-console-consumer.sh --bootstrap-server kafka:9092 --topic camera_frames --from-beginning

# Produce test messages
kafka-console-producer.sh --bootstrap-server kafka:9092 --topic camera_frames
```

## Performance Tuning

### Broker Settings

```properties
# server.properties
num.network.threads=8
num.io.threads=16
socket.send.buffer.bytes=102400
socket.receive.buffer.bytes=102400
socket.request.max.bytes=104857600

# Log settings
num.partitions=3
default.replication.factor=3
min.insync.replicas=2

# Retention settings
log.retention.hours=168  # 7 days
log.segment.bytes=1073741824  # 1GB
log.retention.check.interval.ms=300000  # 5 minutes
```

### JVM Settings

```bash
# Environment variables for Docker
KAFKA_HEAP_OPTS="-Xmx2G -Xms2G"
KAFKA_JVM_PERFORMANCE_OPTS="-server -XX:+UseG1GC -XX:MaxGCPauseMillis=20 -XX:InitiatingHeapOccupancyPercent=35"
```

## Security

### SSL/TLS Configuration

```yaml
# Docker Compose with SSL
services:
  kafka:
    image: bitnami/kafka:3.7
    environment:
      - KAFKA_CFG_LISTENERS=SSL://:9092,CONTROLLER://:9093
      - KAFKA_CFG_ADVERTISED_LISTENERS=SSL://kafka:9092
      - KAFKA_CFG_SECURITY_INTER_BROKER_PROTOCOL=SSL
      - KAFKA_CFG_SSL_KEYSTORE_LOCATION=/opt/bitnami/kafka/config/certs/kafka.keystore.jks
      - KAFKA_CFG_SSL_KEYSTORE_PASSWORD=change-me
      - KAFKA_CFG_SSL_KEY_PASSWORD=change-me
      - KAFKA_CFG_SSL_TRUSTSTORE_LOCATION=/opt/bitnami/kafka/config/certs/kafka.truststore.jks
      - KAFKA_CFG_SSL_TRUSTSTORE_PASSWORD=change-me
```

### SASL Authentication

```yaml
# SASL PLAIN authentication
services:
  kafka:
    image: bitnami/kafka:3.7
    environment:
      - KAFKA_CFG_SECURITY_INTER_BROKER_PROTOCOL=SASL_PLAINTEXT
      - KAFKA_CFG_SASL_ENABLED_MECHANISMS=PLAIN
      - KAFKA_CFG_SASL_MECHANISM_INTER_BROKER_PROTOCOL=PLAIN
      - KAFKA_CFG_SASL_MECHANISM_CONTROLLER_PROTOCOL=PLAIN
```

## Troubleshooting

### Common Issues

1. **Topic creation fails**:
   ```bash
   # Check if Kafka is running
   docker compose ps kafka
   
   # Check logs
   docker compose logs kafka
   ```

2. **Consumer lag**:
   ```bash
   # Check consumer group lag
   kafka-consumer-groups.sh --bootstrap-server kafka:9092 --describe --group my_group
   ```

3. **Message delivery failures**:
   ```bash
   # Check producer logs
   docker compose logs replay_producer
   
   # Check topic details
   kafka-topics.sh --bootstrap-server kafka:9092 --describe --topic camera_frames
   ```

### Health Checks

```bash
# Test Kafka connectivity
kafka-topics.sh --bootstrap-server kafka:9092 --list

# Test message production
echo "test message" | kafka-console-producer.sh --bootstrap-server kafka:9092 --topic test-topic

# Test message consumption
kafka-console-consumer.sh --bootstrap-server kafka:9092 --topic test-topic --from-beginning --max-messages 1
```

## Production Considerations

### Scaling

- **Horizontal scaling**: Add more brokers for higher throughput
- **Partitioning**: Increase partitions for parallel processing
- **Replication**: Use RF=3 for fault tolerance

### Monitoring

- **JMX metrics**: Enable JMX for monitoring
- **Prometheus**: Use kafka_exporter for metrics collection
- **Grafana**: Create dashboards for Kafka metrics

### Backup

- **Topic data**: Kafka topics are replicated across brokers
- **Configuration**: Backup server.properties and topic configurations
- **Consumer offsets**: Monitor and backup consumer group offsets
