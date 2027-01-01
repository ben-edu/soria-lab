"""Run the K04 learner scenario in the disposable K03 CI cluster."""
import json
from pathlib import Path
import select
import subprocess
import tempfile
import time

LAB = Path(__file__).resolve().parents[1] / "labs/day-01/kubernetes"


def kubectl(*args):
    return subprocess.check_output(["kubectl", "-n", "cloudshop", *args], text=True)


def get(*args):
    return json.loads(kubectl("get", *args, "-o", "json"))


def eventually(observe, description):
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        value = observe()
        if value:
            return value
        time.sleep(1)
    raise AssertionError(description)


def ready_orders(exclude_uid=None):
    for pod in get("pods", "-l", "app=commandes")["items"]:
        meta = pod["metadata"]
        if meta["uid"] == exclude_uid or meta.get("deletionTimestamp"):
            continue
        if any(c["type"] == "Ready" and c["status"] == "True" for c in pod.get("status", {}).get("conditions", [])):
            return pod
    return None


def destinations(service):
    slices = get("endpointslices", "-l", "kubernetes.io/service-name=" + service)["items"]
    return [(e.get("targetRef", {}).get("uid"), ip, port["port"])
            for part in slices for e in (part.get("endpoints") or []) if e["conditions"].get("ready")
            for ip in e["addresses"] for port in (part.get("ports") or [])]


def checkout():
    # Wait for the local tunnel to listen before making the simulated purchase.
    process = subprocess.Popen(
        ["kubectl", "port-forward", "-n", "cloudshop", "deployment/catalogue", "18082:8080"],
        stdout=subprocess.PIPE, text=True)
    try:
        assert select.select([process.stdout], [], [], 30)[0], "Catalogue tunnel did not start"
        assert "18082 -> 8080" in process.stdout.readline()
        result = subprocess.check_output([
            "curl", "--fail", "--silent", "--show-error", "--retry", "5", "--retry-delay", "1",
            "--json", '{"product_id":"P01","quantity":2}', "http://127.0.0.1:18082/api/orders"
        ], text=True)
        return json.loads(result)
    finally:
        process.terminate()
        process.wait(timeout=10)


def run():
    kubectl("apply", "-f", str(LAB / "monolith-deployment.yaml"))
    kubectl("rollout", "status", "deployment/monolith", "--timeout=120s")
    image = "cloudshop-commandes:1.0"
    kubectl("run", "temoin", "--image=" + image, "--image-pull-policy=Never")
    kubectl("wait", "--for=condition=Ready", "pod/temoin", "--timeout=120s")
    witness = get("pod", "temoin")
    assert witness["spec"]["containers"][0]["image"].endswith(image)
    assert not witness["metadata"].get("ownerReferences")
    before = eventually(ready_orders, "no ready Commandes Pod")
    assert before["spec"]["containers"][0]["image"].endswith(image)
    owner = before["metadata"]["ownerReferences"][0]
    assert owner["kind"] == "ReplicaSet"
    assert get("replicaset", owner["name"])["metadata"]["ownerReferences"][0]["name"] == "commandes"
    service = get("service", "commandes")
    kubectl("delete", "pod", "temoin")
    kubectl("delete", "pod", before["metadata"]["name"])
    after = eventually(lambda: ready_orders(before["metadata"]["uid"]), "Commandes replacement never Ready")
    assert not kubectl("get", "pod", "temoin", "--ignore-not-found", "-o", "name").strip()
    print("Commandes avant et après :", [(p["metadata"]["name"], p["status"]["podIP"]) for p in (before, after)])
    endpoint = (after["metadata"]["uid"], after["status"]["podIP"], 8080)
    eventually(lambda: destinations("commandes") == [endpoint], "Service did not select replacement")
    current = get("service", "commandes")
    assert (service["metadata"]["uid"], service["spec"]["clusterIP"]) == (current["metadata"]["uid"], current["spec"]["clusterIP"])
    order = checkout()
    assert order["total_cents"] == 5000 and order["order_instance"] == after["metadata"]["name"], order
    print("Commande reçue :", order["total_cents"], order["order_instance"])

    kubectl("apply", "-f", str(LAB / "service-temoin.yaml"))
    kubectl("apply", "-f", str(LAB / "temoin-pod.yaml"))
    kubectl("wait", "--for=condition=Ready", "pod/temoin", "--timeout=120s")
    assert not get("service", "temoin")["spec"].get("selector") and not destinations("temoin")
    witness_service = get("service", "temoin")
    kubectl("label", "pod", "temoin", "app=temoin")
    assert not destinations("temoin")
    # Apply the same Service manifest after the learner adds the selector.
    initial = (LAB / "service-temoin.yaml").read_text()
    connected = initial.replace("  type: ClusterIP\n", "  type: ClusterIP\n  selector:\n    app: temoin\n")
    with tempfile.TemporaryDirectory() as directory:
        manifest = Path(directory) / "service-temoin.yaml"
        manifest.write_text(connected)
        kubectl("apply", "-f", str(manifest))
    configured = get("service", "temoin")
    assert configured["spec"]["selector"] == {"app": "temoin"}
    assert configured["metadata"]["uid"] == witness_service["metadata"]["uid"]
    assert configured["spec"]["clusterIP"] == witness_service["spec"]["clusterIP"]
    witness = get("pod", "temoin")
    endpoint = (witness["metadata"]["uid"], witness["status"]["podIP"], 8080)
    eventually(lambda: destinations("temoin") == [endpoint], "label/selector did not connect witness")
    port = get("service", "temoin")["spec"]["ports"][0]
    assert (port["port"], port["targetPort"]) == (80, 8080)
    kubectl("delete", "pod/temoin", "service/temoin", "deployment/monolith")
    assert {d["metadata"]["name"] for d in get("deployments")["items"]} == {"catalogue", "commandes"}
    assert kubectl("get", "services", "-o", "name").strip() == "service/commandes"
    print("K04 PASS · le cluster retrouve l’état de K03")


if __name__ == "__main__":
    run()
