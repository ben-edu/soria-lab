"""K09: verify the exact manifests, live series, Grafana and HPA on the K08 cluster."""
import base64
import contextlib
import json
import subprocess
import time
import urllib.parse
import urllib.request
from pathlib import Path
from verify_diagnostic import count_orders, order
from verify_configuration import catalogue_tunnel, service_identity
from verify_orchestration import ready, uid
from verify_objects import get

ROOT = Path(__file__).resolve().parents[1] / "labs/day-03/monitoring"
NS = "cloudshop-metrics"

def k(*args, ns=NS):
    return subprocess.check_output(["kubectl", *(["-n", ns] if ns else []), *args], text=True)

def wait(fn, label, timeout=180):
    until = time.monotonic() + timeout
    last = None
    while time.monotonic() < until:
        try:
            last = fn()
            if last:
                print(label, flush=True)
                return last
        except Exception as exc:
            last = str(exc)
        time.sleep(5)
    raise AssertionError(f"{label}: {last}")

def http(port, path, auth=False):
    request = urllib.request.Request(f"http://127.0.0.1:{port}{path}")
    if auth:
        request.add_header("Authorization", "Basic "+base64.b64encode(b"admin:cloudshop-ci-only").decode())
    with urllib.request.urlopen(request, timeout=10) as r:
        return json.load(r)

@contextlib.contextmanager
def tunnel(svc, local, remote):
    proc = subprocess.Popen(["kubectl", "-n", NS, "port-forward", f"svc/{svc}", f"{local}:{remote}"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    try:
        yield
    finally:
        proc.terminate()
        proc.wait(timeout=10)

def query(expr, grafana=False):
    path = "/api/datasources/proxy/uid/cloudshop-prometheus" if grafana else ""
    result = http(13000 if grafana else 19090, path+"/api/v1/query?"+urllib.parse.urlencode({"query":expr}), grafana)
    assert result["status"] == "success", result
    return result["data"]["result"]

def all_targets():
    active = http(19090, "/api/v1/targets")["data"]["activeTargets"]
    assert len(active) == 6 and all(item["health"] == "up" for item in active), [
        (item["labels"]["job"], item["health"], item["lastError"]) for item in active]
    return True

def run():
    db = uid(ready("postgres", 1)[0])
    pvc = uid(get("pvc", "data-postgres-0"))
    services = {app:service_identity(app) for app in ("catalogue","commandes","postgres")}
    saved = count_orders()
    wait(lambda: "True" in k("get","apiservice","v1beta1.metrics.k8s.io"), "Metrics API available")
    wait(lambda: len(k("top","pods",ns="cloudshop").splitlines()) >= 7, "Live resource metrics")
    k("create","namespace",NS)
    for name in ("kube-state-metrics","prometheus"):
        k("apply","-f",str(ROOT / (name+".yaml")),ns=None)
        print(k("rollout","status",f"deployment/{name}","--timeout=180s"), flush=True)
    k("create","secret","generic","grafana-lab-auth","--from-literal=password=cloudshop-ci-only")
    k("apply","-f",str(ROOT / "grafana.yaml"),ns=None)
    print(k("rollout","status","deployment/grafana","--timeout=180s"), flush=True)
    with tunnel("prometheus",19090,9090), tunnel("grafana",13000,3000):
        wait(all_targets,"All six authenticated/HTTP scrape targets up")
        expressions=[
            'up',
            'kube_deployment_status_replicas_available{namespace="cloudshop"}',
            'sum by (pod) (rate(pod_cpu_usage_seconds_total{namespace="cloudshop"}[1m])) * 1000',
            'sum by (pod) (pod_memory_working_set_bytes{namespace="cloudshop"}) / 1024 / 1024',
            'sum(rate(apiserver_request_total[1m]))',
        ]
        for expr in expressions:
            wait(lambda: query(expr), "PromQL: "+expr)
        wait(lambda: http(13000,"/api/health")["database"] == "ok", "Grafana health")
        wait(lambda: len(http(13000,"/api/dashboards/uid/cloudshop",True)["dashboard"]["panels"])==4,
             "Provisioned Grafana dashboard")
        for expr in expressions[:4]:
            wait(lambda: query(expr,True), "Grafana datasource: "+expr)
        try:
            k("autoscale","deployment","catalogue","--min=3","--max=5","--cpu=20%",ns="cloudshop")
            wait(lambda: "<unknown>" not in k("get","hpa",ns="cloudshop"), "HPA metrics present")
            k("apply","-f",str(ROOT/"charge.yaml"),ns="cloudshop")
            wait(lambda: json.loads(k("get","deployment","catalogue","-o","json",ns="cloudshop"))["spec"]["replicas"] > 3,
                 "HPA increased replicas in response to HTTP traffic",timeout=220)
            print(k("get","hpa",ns="cloudshop"),flush=True)
        finally:
            k("delete","pod","charge-catalogue","--ignore-not-found",ns="cloudshop")
            k("delete","hpa","catalogue","--ignore-not-found",ns="cloudshop")
            k("scale","deployment/catalogue","--replicas=3",ns="cloudshop")
            k("rollout","status","deployment/catalogue","--timeout=120s",ns="cloudshop")
    assert len(ready("catalogue",3)) == 3
    assert len(ready("commandes",2)) == 2
    assert uid(ready("postgres",1)[0]) == db
    assert uid(get("pvc","data-postgres-0")) == pvc
    assert count_orders() == saved
    assert all(service_identity(app)==old for app,old in services.items())
    with catalogue_tunnel():
        order(200)
    assert count_orders() == saved+1
    print("CloudShop K09 PASS: metrics, Grafana, HPA, retained data and business contract.",flush=True)

if __name__ == "__main__":
    run()
