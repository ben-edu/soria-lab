"""Verify the K06 learner scenario, starting with the real retained K05 state."""
from verify_objects import kubectl, get, eventually, destinations
from verify_configuration import (
    MESSAGE_A, MESSAGE_B, catalogue_tunnel, request, service_identity,
)


def ready_pods(app, count):
    pods = [pod for pod in get("pods", "-l", "app=" + app)["items"]
            if not pod["metadata"].get("deletionTimestamp")]
    return pods if len(pods) == count and all(
        any(c["type"] == "Ready" and c["status"] == "True"
            for c in pod.get("status", {}).get("conditions", []))
        for pod in pods) else None


def ready(app, count):
    return eventually(lambda: ready_pods(app, count), f"{app} not Ready at {count}")


def uid(pod):
    return pod["metadata"]["uid"]


def name(pod):
    return pod["metadata"]["name"]


def env(pod):
    return kubectl("exec", name(pod), "--", "printenv", "SHOP_MESSAGE").strip()


def check_endpoints(app, pods):
    wanted = {(uid(p), p["status"]["podIP"], 8080) for p in pods}
    eventually(lambda: set(destinations(app)) == wanted, f"{app} endpoints differ")


def check_orders_version(pods, version):
    for pod in pods:
        assert pod["spec"]["containers"][0]["image"].endswith("cloudshop-commandes:" + version)
        assert kubectl("exec", name(pod), "--", "cat", "/app/VERSION").strip() == version
        assert kubectl("exec", name(pod), "--", "ls", "/run/cloudshop-secrets").strip() == "DB_PASSWORD"


def order(version):
    result = request("/api/orders", "--json", '{"product_id":"P01","quantity":2}')
    assert result["total_cents"] == 5000 and result["order_version"] == version, result
    assert ("Merci pour votre commande" in result["message"]) == (version == "1.1"), result
    print("CloudShop order:", result["order_version"], result["total_cents"], result["message"], flush=True)


def run():
    catalogue_service = service_identity("catalogue")
    order_service = service_identity("commandes")
    initial = ready("catalogue", 1)[0]
    old = uid(initial)
    assert env(initial) == MESSAGE_A
    assert get("configmap", "cloudshop-config")["data"]["SHOP_MESSAGE"] == MESSAGE_B
    old_template = get("deployment", "catalogue")["spec"]["template"]
    old_revision = get("deployment", "catalogue")["metadata"]["annotations"]["deployment.kubernetes.io/revision"]

    kubectl("scale", "deployment/catalogue", "--replicas=3")
    kubectl("rollout", "status", "deployment/catalogue", "--timeout=120s")
    scaled = ready("catalogue", 3)
    assert {uid(p): env(p) for p in scaled}[old] == MESSAGE_A
    assert all(env(p) == MESSAGE_B for p in scaled if uid(p) != old)
    assert get("deployment", "catalogue")["spec"]["template"] == old_template
    assert get("deployment", "catalogue")["metadata"]["annotations"]["deployment.kubernetes.io/revision"] == old_revision
    check_endpoints("catalogue", scaled)
    print("Scaling: A retained, B on two new Pods.", flush=True)

    kubectl("delete", "pod", name(initial))
    repaired = ready("catalogue", 3)
    ids = {uid(p) for p in repaired}
    assert old not in ids and len(ids & {uid(p) for p in scaled}) == 2
    assert all(env(p) == MESSAGE_B for p in repaired)
    check_endpoints("catalogue", repaired)
    print("Self-healing: two surviving Pods, one replacement, all B.", flush=True)

    kubectl("scale", "deployment/commandes", "--replicas=2")
    kubectl("rollout", "status", "deployment/commandes", "--timeout=120s")
    before = ready("commandes", 2)
    check_orders_version(before, "1.0")
    check_endpoints("commandes", before)
    previous_template = get("deployment", "commandes")["spec"]["template"]
    before_revision = get("deployment", "commandes")["metadata"]["annotations"]["deployment.kubernetes.io/revision"]

    with catalogue_tunnel():
        assert request("/info")["shop_message"] == MESSAGE_B
        order("1.0")
        kubectl("set", "image", "deployment/commandes", "commandes=cloudshop-commandes:1.1")
        kubectl("rollout", "status", "deployment/commandes", "--timeout=120s")
        updated = ready("commandes", 2)
        assert not {uid(p) for p in before} & {uid(p) for p in updated}
        check_orders_version(updated, "1.1")
        check_endpoints("commandes", updated)
        assert get("deployment", "commandes")["metadata"]["annotations"]["deployment.kubernetes.io/revision"] != before_revision
        order("1.1")

        kubectl("rollout", "history", "deployment/commandes")
        kubectl("rollout", "undo", "deployment/commandes")
        kubectl("rollout", "status", "deployment/commandes", "--timeout=120s")
        rolled_back = ready("commandes", 2)
        assert not {uid(p) for p in updated} & {uid(p) for p in rolled_back}
        check_orders_version(rolled_back, "1.0")
        check_endpoints("commandes", rolled_back)
        assert get("deployment", "commandes")["spec"]["template"] == previous_template
        order("1.0")
        assert request("/info")["shop_message"] == MESSAGE_B

    assert get("configmap", "cloudshop-config")["data"]["SHOP_MESSAGE"] == MESSAGE_B
    assert service_identity("catalogue") == catalogue_service
    assert service_identity("commandes") == order_service
    assert {uid(p) for p in ready("catalogue", 3)} == ids
    assert {d["metadata"]["name"]: d["status"]["readyReplicas"] for d in get("deployments")["items"]} == {"catalogue": 3, "commandes": 2}
    print("K06 PASS: scaling, replacement, update 1.1 / rollback 1.0, unchanged Services & configuration; state retained for K07.")


if __name__ == "__main__":
    run()
