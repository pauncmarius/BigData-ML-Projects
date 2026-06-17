"""
Producer for PAYMENTS — Paun Marius
Generates payment events that reference orders.

Key choice: order_id
  -> Same key as the orders topic. A payment for order X lands in the partition
     that mirrors order X (per-key partitioning is deterministic), so any
     downstream consumer can co-locate joins.
"""
import json
import random
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from confluent_kafka import Producer

BOOTSTRAP = "localhost:9092,localhost:9094,localhost:9096"
TOPIC = "payments" # Topicul logic unde trimitem datele

ORDER_POOL_FILE = Path("sinks/known_order_ids.txt")

conf = {
    "bootstrap.servers": BOOTSTRAP,
    "acks": "all",              # Așteptăm confirmarea de la lider și toate replicile In-Sync
    "enable.idempotence": True, # Previne scrierea de mesaje duplicate în caz de eroare de rețea
    "linger.ms": 50,            # Așteptăm 50ms pentru a trimite mesaje în batch-uri
    "client.id": "producer-payments-marius",
}

producer = Producer(conf)


def delivery_callback(err, msg):
    """
    Funcție apelată asincron de Kafka imediat după ce mesajul a fost acceptat sau respins.
    """
    if err is not None:
        print(f"[PAYMENTS] DELIVERY FAILED: {err}")
    else:
        print(
            f"[PAYMENTS] OK key={msg.key().decode()} "
            f"partition={msg.partition()} offset={msg.offset()}"
        )


def pick_order_id():
    """
    Simulează procesul de business: extrage un order_id real, generat anterior 
    de colegul meu, pentru a asocia plata cu o comandă existentă.
    """
    if ORDER_POOL_FILE.exists():
        lines = ORDER_POOL_FILE.read_text().splitlines()
        if lines:
            return random.choice(lines[-200:])  # Alegem una dintre 200 de comenzi recente
    return str(uuid.uuid4()) # Fallback de siguranță dacă fișierul nu există încă


def make_payment():
    """
    Generează payload-ul mesajului (valoarea) și returnează un tuplu (cheie, valoare).
    """
    order_id = pick_order_id()
    return order_id, {
        "payment_id": str(uuid.uuid4()),
        "order_id": order_id,
        "status": random.choices(
            ["APPROVED", "DECLINED"], weights=[0.85, 0.15]
        )[0],
        "amount_eur": round(random.uniform(10, 500), 2),
        "method": random.choice(["CARD", "PAYPAL", "BANK_TRANSFER"]),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def main():
    print(f"Producing to {TOPIC} on {BOOTSTRAP}. Ctrl+C to stop.")
    sent = 0
    try:
        while True:
            # Generăm cheia (order_id) și valoarea (detaliile plății)
            key, value = make_payment()
            
            # Împingem (publish) mesajul către broker
            producer.produce(
                topic=TOPIC,
                key=key.encode("utf-8"), # CHEIA KAFKA
                value=json.dumps(value).encode("utf-8"),
                callback=delivery_callback,
            )
            
            # Forțează producătorul să citească răspunsurile de la broker (callback-urile) în background
            producer.poll(0)
            
            sent += 1
            time.sleep(random.uniform(0.8, 2.0))
            
    except KeyboardInterrupt:
        print(f"\nStopping. Sent {sent} payments. Flushing...")
    finally:
        # Așteaptă până la 10 secunde ca mesajele rămase în memorie să fie expediate înainte de a închide
        producer.flush(timeout=10)
        print("Done.")


if __name__ == "__main__":
    main()