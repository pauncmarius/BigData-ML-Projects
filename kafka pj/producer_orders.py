"""
Producer for ORDERS — Voicu Eduard Constantin
Generates synthetic e-commerce orders and publishes them to the `orders` topic.

Key choice: order_id
  -> All future events for the same order (including its payment) hash to the
     same partition, preserving per-order ordering and enabling co-located joins.

Delivery: acks=all + min.insync.replicas=2 (set on broker) -> durability-optimized.
"""
import json
import random
import time
import uuid
from datetime import datetime, timezone
from confluent_kafka import Producer
from faker import Faker

fake = Faker()

BOOTSTRAP = "localhost:9092,localhost:9094,localhost:9096"
TOPIC = "orders"

# Durability-optimized producer config
conf = {
    "bootstrap.servers": BOOTSTRAP,
    "acks": "all",              # wait for all in-sync replicas
    "enable.idempotence": True, # avoid duplicate writes on retry
    "linger.ms": 50,            # small batch window for throughput
    "client.id": "producer-orders-eduard",
}

producer = Producer(conf)


def delivery_callback(err, msg):
    """Called once per record after Kafka confirms (or rejects) the write."""
    if err is not None:
        print(f"[ORDERS] DELIVERY FAILED: {err}")
    else:
        print(
            f"[ORDERS] OK key={msg.key().decode()} "
            f"partition={msg.partition()} offset={msg.offset()}"
        )


def make_order():
    """Build one fake order record."""
    order_id = str(uuid.uuid4())
    return order_id, {
        "order_id": order_id,
        "customer_id": f"CUST-{random.randint(1000, 9999)}",
        "items": [fake.word() for _ in range(random.randint(1, 4))],
        "total_eur": round(random.uniform(10, 500), 2),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def main():
    print(f"Producing to {TOPIC} on {BOOTSTRAP}. Ctrl+C to stop.")
    sent = 0
    try:
        while True:
            key, value = make_order()
            producer.produce(
                topic=TOPIC,
                key=key.encode("utf-8"),
                value=json.dumps(value).encode("utf-8"),
                callback=delivery_callback,
            )
            producer.poll(0)  # serve delivery callbacks
            sent += 1
            time.sleep(random.uniform(0.5, 1.5))  # ~1 order/sec
    except KeyboardInterrupt:
        print(f"\nStopping. Sent {sent} orders. Flushing...")
    finally:
        producer.flush(timeout=10)
        print("Done.")


if __name__ == "__main__":
    main()