"""Verify K05 after K04 in the existing disposable CloudShop cluster."""
from contextlib import contextmanager
import json
from pathlib import Path
import select
import subprocess
import tempfile

from verify_objects import kubectl, get, eventually, destinations

LAB = Path(__file__).resolve().parents[1] / "labs/day-02/configuration"
INITIAL = "Bienvenue dans CloudShop"
MESSAGE_A = "Bienvenue chez CloudShop"
MESSAGE_B = "CloudShop - Nouvelle collection"


def apply(name):
    kubectl("apply", "-f", str(LAB / name))


def ready_catalogue():
    pods = get("pods", "-l", "app=catalogue")["items"]
    for pod in pods:
        if pod["metadata"].get("deletionTimestamp"):
            continue
        if any(c["type"] == "Ready" and c["status"] == "True"
               for c in pod.get("status", {}).get("conditions", [])):
            return pod
    return None


@contextmanager
def catalogue_tunnel():
    process = subprocess.Popen(
        ["kubectl", "port-forward", "svc/catalogue", "18083:8080", "-n", "cloudshop"],
        stdout=subprocess.PIPE, text=True)
    try:
        assert select.select([process.stdout], [], [], 30)[0], "Catalogue tunnel did not start"
        assert "18083 -> 8080" in process.stdout.readline()
        yield
    finally:
        process.terminate()
        process.wait(timeout=10)


def request(path, *args):
    return json.loads(subprocess.check_output(
        ["curl", "--fail", "--silent", "--show-error", "--retry", "5", "--retry-delay", "1",
         *args, "http://127.0.0.1:18083" + path], text=True))


def service_identity(name):
    service = get("service", name)
    return service["metadata"]["uid"], service["spec"]["clusterIP"]


def run():
    assert {d["metadata"]["name"] for d in get("deployments")["items"]} == {"catalogue", "commandes"}
    order_service = service_identity("commandes")
    apply("catalogue-service.yaml")
    catalogue_service = service_identity("catalogue")
    before = eventually(ready_catalogue, "Catalogue not Ready")
    endpoint = (before["metadata"]["uid"], before["status"]["podIP"], 8080)
    eventually(lambda: destinations("catalogue") == [endpoint], "Catalogue Service missing endpoint")
    with catalogue_tunnel():
        assert request("/info")["shop_message"] == INITIAL

    apply("cloudshop-config.yaml")
    apply("catalogue-configured.yaml")
    kubectl("rollout", "status", "deployment/catalogue", "--timeout=120s")
    current = eventually(ready_catalogue, "Configured Catalogue not Ready")
    assert current["metadata"]["uid"] != before["metadata"]["uid"]
    container = current["spec"]["containers"][0]
    assert container["image"] == before["spec"]["containers"][0]["image"]
    assert {"name": "ORDERS_URL", "value": "http://commandes:8080"} in container["env"]
    assert {"name": "SHOP_MESSAGE", "valueFrom": {"configMapKeyRef": {
        "name": "cloudshop-config", "key": "SHOP_MESSAGE"}}} in container["env"]
    endpoint = (current["metadata"]["uid"], current["status"]["podIP"], 8080)
    eventually(lambda: destinations("catalogue") == [endpoint], "Service did not select configured Pod")

    with catalogue_tunnel():
        initial = request("/info")
        assert initial["shop_message"] == MESSAGE_A and initial["version"] == "1.0"
        text = (LAB / "cloudshop-config.yaml").read_text()
        with tempfile.TemporaryDirectory() as directory:
            manifest = Path(directory) / "cloudshop-config.yaml"
            manifest.write_text(text.replace(MESSAGE_A, MESSAGE_B))
            kubectl("apply", "-f", str(manifest))
        assert get("configmap", "cloudshop-config")["data"]["SHOP_MESSAGE"] == MESSAGE_B
        observed = request("/info")
        assert observed["shop_message"] == MESSAGE_A and observed["instance"] == initial["instance"]
        print("ConfigMap :", MESSAGE_B, "| Pod :", observed["shop_message"], flush=True)

        apply("cloudshop-secret-demo.yaml")
        apply("commandes-with-secret.yaml")
        kubectl("rollout", "status", "deployment/commandes", "--timeout=120s")
        assert kubectl("exec", "deploy/commandes", "--", "ls", "/run/cloudshop-secrets").strip() == "DB_PASSWORD"
        orders = get("deployment", "commandes")["spec"]["template"]["spec"]
        volume = next(v for v in orders["volumes"] if v["name"] == "database-secret")
        assert volume["secret"]["secretName"] == "cloudshop-db-secret"
        assert orders["containers"][0]["volumeMounts"] == [{"name": "database-secret",
            "mountPath": "/run/cloudshop-secrets", "readOnly": True}]
        eventually(lambda: len(destinations("commandes")) == 1, "Commandes Service not ready")
        # Verify the simulated order still uses the real Service between both applications.
        order = request("/api/orders", "--json", '{"product_id":"P01","quantity":2}')
        assert order["total_cents"] == 5000 and order["order_version"] == "1.0", order
        assert request("/info")["shop_message"] == MESSAGE_A

    assert service_identity("catalogue") == catalogue_service
    assert service_identity("commandes") == order_service
    assert ready_catalogue()["metadata"]["uid"] == current["metadata"]["uid"]
    assert all(d["status"]["readyReplicas"] == 1 for d in get("deployments")["items"])
    print("K05 PASS · ConfigMap B, Catalogue A, Secret monté, commande 50 €, état conservé pour K06")


if __name__ == "__main__":
    run()
