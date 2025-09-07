"""
Kafka utilities for producer and consumer operations.
"""
import json
import os
from datetime import datetime
from typing import Dict, Any, Optional
from kafka import KafkaProducer, KafkaConsumer
from kafka.errors import KafkaError
from loguru import logger


def json_serializer(obj):
    """Custom JSON serializer that handles datetime objects."""
    if isinstance(obj, datetime):
        return obj.isoformat()
    raise TypeError(f"Object of type {type(obj)} is not JSON serializable")


def get_kafka_config() -> Dict[str, Any]:
    """Get Kafka configuration from environment variables."""
    return {
        'bootstrap_servers': os.getenv('KAFKA_BROKERS', 'broker:29092').split(','),
        'value_serializer': lambda v: json.dumps(v, default=json_serializer).encode('utf-8'),
        'value_deserializer': lambda m: json.loads(m.decode('utf-8')),
        'key_serializer': lambda k: k.encode('utf-8') if k else None,
        'key_deserializer': lambda k: k.decode('utf-8') if k else None,
    }


def get_producer() -> KafkaProducer:
    """Create and return a Kafka producer."""
    config = get_kafka_config()
    # Remove deserializers for producer
    config.pop('value_deserializer', None)
    config.pop('key_deserializer', None)
    
    try:
        producer = KafkaProducer(**config)
        logger.info("Kafka producer created successfully")
        return producer
    except KafkaError as e:
        logger.error(f"Failed to create Kafka producer: {e}")
        raise


def get_consumer(topic: str, group_id: str, auto_offset_reset: str = 'latest') -> KafkaConsumer:
    """Create and return a Kafka consumer."""
    config = get_kafka_config()
    # Remove serializers for consumer
    config.pop('value_serializer', None)
    config.pop('key_serializer', None)
    
    config.update({
        'group_id': group_id,
        'auto_offset_reset': auto_offset_reset,
        'enable_auto_commit': True,
        'auto_commit_interval_ms': 1000,
    })
    
    try:
        consumer = KafkaConsumer(topic, **config)
        logger.info(f"Kafka consumer created for topic '{topic}' with group '{group_id}'")
        return consumer
    except KafkaError as e:
        logger.error(f"Failed to create Kafka consumer: {e}")
        raise


def safe_send(producer: KafkaProducer, topic: str, value: Dict[str, Any], key: Optional[str] = None) -> bool:
    """Safely send a message to Kafka topic."""
    try:
        future = producer.send(topic, value=value, key=key)
        record_metadata = future.get(timeout=10)
        logger.debug(f"Message sent to {topic} partition {record_metadata.partition} offset {record_metadata.offset}")
        return True
    except KafkaError as e:
        logger.error(f"Failed to send message to {topic}: {e}")
        return False


def safe_commit(consumer: KafkaConsumer) -> bool:
    """Safely commit consumer offsets."""
    try:
        consumer.commit()
        return True
    except KafkaError as e:
        logger.error(f"Failed to commit consumer offsets: {e}")
        return False


def create_topics_if_not_exist(producer: KafkaProducer, topics: list[str]) -> None:
    """Create Kafka topics if they don't exist."""
    from kafka.admin import KafkaAdminClient, NewTopic
    from kafka.errors import TopicAlreadyExistsError
    
    try:
        admin_client = KafkaAdminClient(
            bootstrap_servers=producer.config['bootstrap_servers'],
            client_id='topic_creator'
        )
        
        topic_list = [NewTopic(name=topic, num_partitions=1, replication_factor=1) for topic in topics]
        
        try:
            admin_client.create_topics(new_topics=topic_list, validate_only=False)
            logger.info(f"Created topics: {topics}")
        except TopicAlreadyExistsError:
            logger.info(f"Topics already exist: {topics}")
            
    except Exception as e:
        logger.error(f"Failed to create topics: {e}")
        raise
