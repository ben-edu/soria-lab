"""Check the real three-node lab on an isolated GitHub Actions runner."""
import json
import subprocess

def kubectl(*args):
    return subprocess.check_output(["kubectl", *args], text=True)

assert kubectl("config", "current-context").strip() == "k3d-cloudshop-k8s"
assert kubectl("config", "view", "--minify", "-o", "jsonpath={.clusters[0].cluster.server}").strip() == "https://127.0.0.1:16443"
nodes = json.loads(kubectl("get", "nodes", "-o", "json"))["items"]
expected = {"k3d-cloudshop-k8s-server-0", "k3d-cloudshop-k8s-agent-0", "k3d-cloudshop-k8s-agent-1"}
assert {n["metadata"]["name"] for n in nodes} == expected
assert all(any(c["type"]=="Ready" and c["status"]=="True" for c in n["status"]["conditions"]) for n in nodes)
assert all(n["status"]["nodeInfo"]["containerRuntimeVersion"].startswith("containerd://") for n in nodes)
version = json.loads(kubectl("get","--raw","/version"))
assert version["gitVersion"] == "v1.35.5+k3s1", version["gitVersion"]
assert kubectl("auth","can-i","list","nodes").strip() == "yes"
pods = json.loads(kubectl("get","pods","-n","kube-system","-l","k8s-app=kube-dns","-o","json"))["items"]
assert pods and all(p["spec"]["nodeName"] in expected for p in pods)
assert all(any(c["type"]=="Ready" and c["status"]=="True" for c in p["status"]["conditions"]) for p in pods)
publish=json.loads(subprocess.check_output(["docker","inspect","k3d-cloudshop-k8s-serverlb"], text=True))[0]["NetworkSettings"]["Ports"]
assert any(b.get("HostIp")=="127.0.0.1" and b.get("HostPort")=="16443" for bindings in publish.values() if bindings for b in bindings)
assert not any(b.get("HostPort")=="16443" and b.get("HostIp")!="127.0.0.1" for bindings in publish.values() if bindings for b in bindings)
assert not json.loads(kubectl("get","pods","-o","json"))["items"]
namespaces = {x["metadata"]["name"] for x in json.loads(kubectl("get","namespaces","-o","json"))["items"]}
assert {"default", "kube-system", "kube-public", "kube-node-lease"} <= namespaces
assert "cloudshop" not in namespaces
assert "retained-test" in kubectl("config","get-contexts","-o","name").splitlines()
print("PASS: three ready nodes, containerd, local API, expected version and context, DNS ready; no CloudShop deployment.")
