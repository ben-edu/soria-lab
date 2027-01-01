"""CloudShop 1.2: store demonstration orders; no payments or personal data."""
import os
from pathlib import Path

import psycopg
from http_common import serve
from orders_logic import calculate

def route(h):
    if h.command != "POST" or h.route_path != "/internal/orders":
        return h.send(404, {"error": "Route inconnue"})
    data = h.body()
    status, result = calculate(data.get("product"), data.get("quantity"))
    if status != 200:
        return h.send(status, result)
    try:
        with psycopg.connect(
            host=os.environ["DB_HOST"], dbname=os.environ["DB_NAME"],
            user=os.environ["DB_USER"],
            password=Path("/run/cloudshop-secrets/DB_PASSWORD").read_text(),
            connect_timeout=3,
            options="-c statement_timeout=1500",
        ) as connection:
            row = connection.execute(
                "INSERT INTO commandes (product_id, quantity, total_cents) "
                "VALUES (%s, %s, %s) RETURNING id",
                (result["product_id"], result["quantity"], result["total_cents"]),
            ).fetchone()
        result["order_id"] = row[0]
        result["message"] = "Commande de démonstration enregistrée"
    except (psycopg.Error, OSError):
        return h.send(503, {"error": "Stockage Commandes indisponible"})
    return h.send(200, result)

if __name__ == "__main__":
    serve("commandes", route)
