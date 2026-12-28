"""Test métier HTTP interne au Pod Catalogue ; aucun changement Kubernetes."""
import json
import socket
from urllib.request import Request, urlopen

def call(url, data=None):
    request = Request(url, data=None if data is None else json.dumps(data).encode(),
                      headers={"Content-Type": "application/json"} if data else {})
    with urlopen(request, timeout=5) as response:
        return response.status, json.load(response)

print("DNS commandes :", socket.gethostbyname("commandes"))
status, health = call("http://commandes:8080/health")
assert status == 200, health
print("Commandes /health :", status)
status, products = call("http://127.0.0.1:8080/api/products")
assert status == 200 and len(products) == 3, products
print("Catalogue /api/products :", status, "-", len(products), "produits")
status, order = call("http://127.0.0.1:8080/api/orders", {"product_id": "P01", "quantity": 2})
assert status == 200 and order["total_cents"] == 5000 and order["order_version"] == "1.0", order
print("Commande simulée :", status, "-", order["total_cents"], "centimes")
print("Version :", order["order_version"], "| Instance :", order["order_instance"])
