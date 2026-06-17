"""
Consumer — analytics on payments only. Counts APPROVED vs DECLINED per minute
and writes a rolling CSV.

Consumer group: 'analytics-group' (DIFFERENT from enrichment-group)
  -> Both consumer groups receive every payment record independently — this
     demonstrates that Kafka delivers each record to each consumer group,
     but only ONCE per group.
"""
import csv
import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from confluent_kafka import Consumer, KafkaException

BOOTSTRAP = "localhost:9092,localhost:9094,localhost:9096"
GROUP_ID = "analytics-group"
SINK_FILE = Path("sinks/payment_stats.csv")
SINK_FILE.parent.mkdir(exist_ok=True)

conf = {
    "bootstrap.servers": BOOTSTRAP,
    "group.id": GROUP_ID,
    "auto.offset.reset": "earliest",
    "enable.auto.commit": True,
    "client.id": "consumer-analytics",
}

consumer = Consumer(conf)
consumer.subscribe(["payments"])

stats = defaultdict(lambda: {"APPROVED": 0, "DECLINED": 0, "total_eur": 0.0})


def flush_csv():
    with SINK_FILE.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["minute", "approved", "declined", "total_eur"])
        for minute, row in sorted(stats.items()):
            w.writerow([minute, row["APPROVED"], row["DECLINED"], round(row["total_eur"], 2)])


def main():
    print(f"Consuming payments (group={GROUP_ID}). Ctrl+C to stop.")
    msg_count = 0
    try:
        while True:
            msg = consumer.poll(timeout=1.0)
            if msg is None:
                continue
            if msg.error():
                raise KafkaException(msg.error())

            value = json.loads(msg.value().decode("utf-8"))
            minute = value["timestamp"][:16]  # 'YYYY-MM-DDTHH:MM'
            status = value["status"]
            stats[minute][status] += 1
            if status == "APPROVED":
                stats[minute]["total_eur"] += value["amount_eur"]

            msg_count += 1
            print(
                f"[ANALYTICS] partition={msg.partition()} offset={msg.offset()} "
                f"{status} {value['amount_eur']:.2f} EUR | total msgs={msg_count}"
            )

            if msg_count % 5 == 0:
                flush_csv()

    except KeyboardInterrupt:
        print("\nStopping... writing final CSV.")
        flush_csv()
    finally:
        consumer.close()


if __name__ == "__main__":
    main()