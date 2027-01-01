"""Verify K07 after K06, including real SQL persistence through Pod replacement."""
from pathlib import Path
import subprocess
import time

from verify_objects import kubectl, get, eventually
from verify_configuration import catalogue_tunnel, request, service_identity, MESSAGE_B
from verify_orchestration import ready, uid, check_orders_version, env, check_endpoints

LAB = Path(__file__).resolve().parents[1] / "labs/day-03/storage"

def sql(query):
    return kubectl("exec", "postgres-0", "--", "psql", "-U", "cloudshop",
                   "-d", "cloudshop", "-At", "-c", query).strip()

def order():
    # A Deployment can finish before Service forwarding rules converge.
    # Only retry a response from the old, non-persistent implementation:
    # never retry a successfully persisted order (which would duplicate it).
    for attempt in range(10):
        result = request("/api/orders", "--json", '{"product_id":"P01","quantity":2}')
        if result.get("order_version") != "1.0":
            break
        assert "order_id" not in result, result
        print("Service still routed to the old non-persistent version; waiting for convergence.", flush=True)
        time.sleep(2)
    assert result["total_cents"] == 5000 and result["order_version"] == "1.2", result
    assert result["message"] == "Commande de démonstration enregistrée"
    assert isinstance(result["order_id"], int)
    return result["order_id"]

def run():
    catalogue = service_identity("catalogue")
    commandes = service_identity("commandes")
    assert len(ready("catalogue", 3)) == 3
    check_orders_version(ready("commandes", 2), "1.0")
    sc = get("storageclass", "local-path")
    assert sc["provisioner"] == "rancher.io/local-path"
    assert sc["volumeBindingMode"] == "WaitForFirstConsumer"
    kubectl("apply", "-f", str(LAB / "postgres.yaml"))
    kubectl("rollout", "status", "statefulset/postgres", "--timeout=180s")
    first = ready("postgres", 1)[0]
    assert first["metadata"]["name"] == "postgres-0"
    assert get("service", "postgres")["spec"]["clusterIP"] == "None"
    claim = get("pvc", "data-postgres-0")
    assert claim["status"]["phase"] == "Bound"
    pv = get("pv", claim["spec"]["volumeName"])
    assert pv["spec"]["claimRef"]["uid"] == uid(claim)
    assert pv["spec"]["storageClassName"] == "local-path"
    assert pv["spec"]["nodeAffinity"]
    subprocess.run(["kubectl", "exec", "-i", "postgres-0", "-n", "cloudshop",
                    "--", "psql", "-v", "ON_ERROR_STOP=1", "-U", "cloudshop", "-d", "cloudshop"],
                   input=(LAB/"schema.sql").read_text(), text=True, check=True)
    kubectl("apply", "-f", str(LAB / "commandes-persistence.yaml"))
    kubectl("rollout", "status", "deployment/commandes", "--timeout=180s")
    pods = ready("commandes", 2)
    check_orders_version(pods, "1.2")
    check_endpoints("commandes", pods)
    with catalogue_tunnel():
        first_id = order()
        rows = sql("SELECT id, product_id, quantity, total_cents FROM commandes ORDER BY id;")
        assert rows == f"{first_id}|P01|2|5000", rows
        kubectl("exec", "postgres-0", "--", "sh", "-c", "echo TEMPORAIRE > /temporaire/probe.txt")
        assert kubectl("exec", "postgres-0", "--", "cat", "/temporaire/probe.txt").strip() == "TEMPORAIRE"
        print("Real order committed; ephemeral marker created.", flush=True)
        kubectl("delete", "pod", "postgres-0")
        def replaced():
            pods = get("pods", "-l", "app=postgres")["items"]
            return next((p for p in pods if uid(p) != uid(first)
                and p["metadata"]["name"] == "postgres-0"
                and not p["metadata"].get("deletionTimestamp")
                and any(c["type"]=="Ready" and c["status"]=="True"
                        for c in p.get("status", {}).get("conditions", []))), None)
        second = eventually(replaced, "Postgres replacement not ready")
        assert second["spec"]["nodeName"] == first["spec"]["nodeName"]
        assert uid(get("pvc", "data-postgres-0")) == uid(claim)
        assert uid(get("pv", claim["spec"]["volumeName"])) == uid(pv)
        assert kubectl("exec", "postgres-0", "--", "ls", "/temporaire").strip() == ""
        assert sql("SELECT id, product_id, quantity, total_cents FROM commandes ORDER BY id;") == rows
        print("Replacement Pod: same name, new UID, same PVC/PV, SQL retained, emptyDir cleared.", flush=True)
        second_id = order()
        assert second_id != first_id
        assert sql("SELECT count(*) FROM commandes;") == "2"
    assert service_identity("catalogue") == catalogue and service_identity("commandes") == commandes
    assert all(env(p) == MESSAGE_B for p in ready("catalogue", 3))
    check_orders_version(ready("commandes", 2), "1.2")
    print("CloudShop K07 final state verified.", flush=True)

if __name__ == "__main__":
    run()
