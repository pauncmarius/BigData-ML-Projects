"""
Consumer — joins orders with their payments and writes enriched JSONL.

- Subscribes to BOTH `orders` and `payments`
- Holds orders in memory until matching payment arrives
- Writes enriched records (order + payment status) to sinks/enriched_orders.jsonl
- Also appends order_ids to sinks/known_order_ids.txt so payment producer can reference them
"""
import json
from pathlib import Path
from confluent_kafka import Consumer, KafkaException

BOOTSTRAP = "localhost:9092,localhost:9094,localhost:9096"
GROUP_ID = "enrichment-group" 

# Destinația finală structurată (Sink) și fișierul de legătură pentru producătorul de plăți
SINK_FILE = Path("sinks/enriched_orders.jsonl")
ORDER_POOL_FILE = Path("sinks/known_order_ids.txt")
SINK_FILE.parent.mkdir(exist_ok=True)

# Configurația Consumatorului
conf = {
    "bootstrap.servers": BOOTSTRAP,
    "group.id": GROUP_ID,
    "auto.offset.reset": "earliest",
    "enable.auto.commit": True,     #Kafka ține minte automat ultimul offset citit de acest grup, in ca zde eroare sau restart nu pierdem date
    "client.id": "consumer-enrichment",
}

consumer = Consumer(conf)

# Ne abonăm simultan la AMBELE topicuri
consumer.subscribe(["orders", "payments"])

pending_orders = {}   # order_id -> comanda (așteaptă plata)
pending_payments = {} # order_id -> plata (a sosit înaintea comenzii)

def write_enriched(order, payment):
    """
    Îmbină datele (JOIN) și le scrie în format JSONL.
    """
    record = {
        "order_id": order["order_id"],
        "customer_id": order["customer_id"],
        "items": order["items"],
        "total_eur": order["total_eur"],
        "order_timestamp": order["timestamp"],
        "payment_status": payment["status"],
        "payment_method": payment["method"],
        "payment_timestamp": payment["timestamp"],
    }
    # Scriem record-ul complet în fișierul destinație
    with SINK_FILE.open("a") as f:
        f.write(json.dumps(record) + "\n")
    print(f"[SINK] enriched order {order['order_id'][:8]} -> {payment['status']}")


def main():
    print(f"Consuming orders+payments (group={GROUP_ID}). Ctrl+C to stop.")
    try:
        while True:
            # Citim evenimente din broker. Așteptăm max 1 secundă pe iterație.
            msg = consumer.poll(timeout=1.0)
            if msg is None:
                continue
            if msg.error():
                raise KafkaException(msg.error())

            topic = msg.topic()
            value = json.loads(msg.value().decode("utf-8"))
            key = msg.key().decode("utf-8") if msg.key() else None

            # Printăm în consolă detaliile tehnice ale mesajului consumat
            print(
                f"[IN] topic={topic} partition={msg.partition()} "
                f"offset={msg.offset()} key={key[:8] if key else None}"
            )

            # LOGICA DE JOIN: Verificăm de pe ce topic a venit mesajul
            if topic == "orders":
                # Salvăm ID-ul comenzii ca să-l poată folosi producătorul de plăți
                with ORDER_POOL_FILE.open("a") as f:
                    f.write(value["order_id"] + "\n")

                # Dacă a sosit deja plata pentru această comandă, le unim și le scriem în SINK
                if value["order_id"] in pending_payments:
                    write_enriched(value, pending_payments.pop(value["order_id"]))
                else:
                    # Dacă nu, punem comanda în așteptare
                    pending_orders[value["order_id"]] = value

            elif topic == "payments":
                # Dacă plata a sosit și comanda o așteaptă deja, le unim și le scriem în SINK
                if value["order_id"] in pending_orders:
                    write_enriched(pending_orders.pop(value["order_id"]), value)
                else:
                    # Dacă nu, punem plata în așteptare
                    pending_payments[value["order_id"]] = value

    except KeyboardInterrupt:
        print("\nStopping...")
    finally:
        # Închidem curat conexiunea cu grupul de consumatori și brokerul
        consumer.close()


if __name__ == "__main__":
    main()