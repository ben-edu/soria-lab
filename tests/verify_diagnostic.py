"""Follow K08 in the real disposable cluster left by K07."""
import json
import subprocess

from verify_objects import kubectl, get, eventually
from verify_configuration import catalogue_tunnel, service_identity, MESSAGE_B
from verify_orchestration import ready, uid, name, env, check_endpoints, check_orders_version
from verify_storage import sql

def order(expected_status):
    output = subprocess.check_output(
        ["curl", "--silent", "--show-error", "--max-time", "10",
         "--write-out", "\n%{http_code}", "--json", '{"product_id":"P01","quantity":2}',
         "http://127.0.0.1:18083/api/orders"], text=True)
    body, status = output.rsplit("\n", 1)
    result = json.loads(body)
    assert int(status) == expected_status, (status, result)
    if expected_status == 200:
        assert result["total_cents"] == 5000 and result["order_version"] == "1.2"
        assert isinstance(result["order_id"], int)
    return result

def set_host(host):
    kubectl("set", "env", "deployment/commandes", "DB_HOST="+host)
    kubectl("rollout", "status", "deployment/commandes", "--timeout=120s")
    pods = ready("commandes", 2)
    check_endpoints("commandes", pods)
    assert all(kubectl("exec", name(p), "--", "printenv", "DB_HOST").strip()==host for p in pods)
    return pods

def count_orders():
    return int(sql("SELECT count(*) FROM commandes;"))

def resources(app, request_memory, limit_memory, replicas):
    kubectl("set", "resources", "deployment/"+app,
            "--requests=cpu=100m,memory="+request_memory,
            "--limits=cpu=500m,memory="+limit_memory)
    kubectl("rollout", "status", "deployment/"+app, "--timeout=120s")
    pods = ready(app, replicas)
    check_endpoints(app, pods)
    expected = {"requests":{"cpu":"100m","memory":request_memory},
                "limits":{"cpu":"500m","memory":limit_memory}}
    for pod in pods:
        assert pod["spec"]["containers"][0]["resources"] == expected
        assert pod["status"]["qosClass"] == "Burstable"
    return pods

def run():
    catalogue = service_identity("catalogue")
    commandes = service_identity("commandes")
    postgres = service_identity("postgres")
    db = uid(ready("postgres", 1)[0])
    pvc = uid(get("pvc", "data-postgres-0"))
    assert count_orders() >= 1
    assert all(env(p) == MESSAGE_B for p in ready("catalogue", 3))
    check_orders_version(ready("commandes", 2), "1.2")
    with catalogue_tunnel():
        first = order(200)
        saved = count_orders()
        broken = set_host("postgres-inexistant")
        assert len(broken)==2
        order(503)
        assert count_orders() == saved
        # Both Deployments remain Ready: HTTP health checks do not test SQL.
        assert len(ready("catalogue", 3)) == 3 and len(ready("commandes", 2)) == 2
        for app in ("catalogue", "commandes"):
            eventually(lambda: '"status": 503' in kubectl("logs", "-l", "app="+app, "--tail=50"),
                       app+" did not log the HTTP error")
        assert "postgres-inexistant" in kubectl("describe", "pod", name(broken[0]))
        kubectl("get", "events")
        print("Diagnostic: Ready Pods, HTTP 503 in both log streams, incorrect DB_HOST, no SQL write.", flush=True)
        set_host("postgres")
        recovered = order(200)
        assert recovered["order_id"] != first["order_id"]
        assert count_orders() == saved + 1
        print("Correction: HTTP 200, new persisted order, no database reset.", flush=True)
    resources("catalogue","64Mi","128Mi",3)
    resources("commandes","128Mi","256Mi",2)
    with catalogue_tunnel():
        after = order(200)
        assert after["order_id"] != recovered["order_id"]
    assert count_orders() == saved + 2
    assert uid(ready("postgres",1)[0]) == db
    assert uid(get("pvc","data-postgres-0")) == pvc
    assert service_identity("catalogue") == catalogue
    assert service_identity("commandes") == commandes
    assert service_identity("postgres") == postgres
    assert all(env(p) == MESSAGE_B for p in ready("catalogue",3))
    check_orders_version(ready("commandes",2),"1.2")
    print("CloudShop K08 PASS: Burstable requests/limits on both Deployments; application, PVC and data retained.", flush=True)

if __name__ == "__main__":
    run()
