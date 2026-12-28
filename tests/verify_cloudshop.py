"""Contract check for the isolated CloudShop Docker CI, not a learner script."""
import json
import sys
import time
from urllib.request import Request, build_opener, ProxyHandler
from urllib.error import HTTPError, URLError

opener = build_opener(ProxyHandler({}))

def request(port, path, body=None):
    req = Request(f"http://127.0.0.1:{port}{path}",
                  data=json.dumps(body).encode() if body is not None else None,
                  headers={"Content-Type": "application/json"})
    try:
        with opener.open(req, timeout=4) as response:
            return response.status, json.load(response)
    except HTTPError as exc:
        return exc.code, json.load(exc)

def check(port, mode, expected_order):
    code, info = request(port, "/info")
    assert code == 200 and info["mode"] == mode and info["version"] == "1.0", info
    code, products = request(port, "/api/products")
    assert code == 200 and [(p["id"], p["price_cents"]) for p in products] == [
        ("P01", 2500), ("P02", 1500), ("P03", 4000)]
    code, order = request(port, "/api/orders", {"product_id": "P01", "quantity": 2})
    assert code == expected_order, (code, order)
    if code == 200:
        assert order["total_cents"] == 5000 and order["order_version"] == "1.0", order
    else:
        assert order["error"] == "Service Commandes indisponible", order

expected = {"healthy": 200, "failed": 503, "restored": 200}[sys.argv[1]]
for attempt in range(25):
    try:
        check(18080, "monolithe", 200)
        check(18081, "microservices", expected)
        print(f"PASS {sys.argv[1]}: monolithe 200 / catalogue 200 / commandes {expected}")
        break
    except (OSError, URLError, AssertionError, TimeoutError) as exc:
        if attempt == 24:
            raise
        time.sleep(1)
