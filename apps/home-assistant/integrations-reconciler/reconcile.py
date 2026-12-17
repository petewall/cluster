#!/usr/bin/env python3
import base64
import json
import os
import ssl
import sys
import urllib.request
import urllib.error

NAMESPACE = os.environ.get("NAMESPACE", "home-assistant")
HA_URL = os.environ.get("HA_URL", "http://home-assistant.home-assistant.svc.cluster.local:8123").rstrip("/")
HA_TOKEN = os.environ["HA_TOKEN"]
DRY_RUN = os.environ.get("DRY_RUN", "false").lower() == "true"
CONFIG_PATH = os.environ.get("CONFIG_PATH", "/config/integrations.json")

K8S_API = "https://kubernetes.default.svc"
K8S_TOKEN = open("/var/run/secrets/kubernetes.io/serviceaccount/token").read().strip()
K8S_CA = "/var/run/secrets/kubernetes.io/serviceaccount/ca.crt"


def k8s_get(path):
    req = urllib.request.Request(K8S_API + path, headers={"Authorization": f"Bearer {K8S_TOKEN}"})
    ctx = ssl.create_default_context(cafile=K8S_CA)
    # Python 3.13+ enforces VERIFY_X509_STRICT; some in-cluster CAs lack key usage extensions.
    if hasattr(ssl, "VERIFY_X509_STRICT"):
        ctx.verify_flags &= ~ssl.VERIFY_X509_STRICT
    with urllib.request.urlopen(req, context=ctx) as resp:
        return json.load(resp)


def read_secret(name, key):
    data = k8s_get(f"/api/v1/namespaces/{NAMESPACE}/secrets/{name}")
    raw = (data.get("data") or {}).get(key)
    if raw is None:
        raise RuntimeError(f"secret {name} missing key {key}")
    return base64.b64decode(raw).decode()


def resolve(value):
    if isinstance(value, dict) and "secretKeyRef" in value:
        ref = value["secretKeyRef"]
        return read_secret(ref["name"], ref["key"])
    if isinstance(value, dict):
        return {k: resolve(v) for k, v in value.items()}
    if isinstance(value, list):
        return [resolve(v) for v in value]
    return value


def ha_request(method, path, body=None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(
        HA_URL + path,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {HA_TOKEN}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read()
            return json.loads(raw) if raw else None
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")
        raise RuntimeError(f"HA {method} {path} failed: {e.code} {detail}") from e


def list_entries():
    return ha_request("GET", "/api/config/config_entries/entry")


def run_flow(domain, steps):
    print(f"starting config flow for {domain}")
    flow = ha_request("POST", "/api/config/config_entries/flow", {"handler": domain, "show_advanced_options": True})
    flow_id = flow["flow_id"]
    result = flow
    for i, step in enumerate(steps):
        step_type = result.get("type")
        step_id = result.get("step_id")
        expected = step.get("step_id")
        if expected and step_id != expected:
            raise RuntimeError(f"{domain}: expected step {expected} but got {step_id} ({step_type})")
        if step_type not in ("form", "menu"):
            raise RuntimeError(f"{domain}: unexpected flow state {step_type}: {result}")
        payload = resolve(step.get("input", {}))
        print(f"  submitting step {step_id} ({step_type})")
        result = ha_request("POST", f"/api/config/config_entries/flow/{flow_id}", payload)
        if result.get("type") == "create_entry":
            print(f"  created entry: {result.get('title')}")
            return result
        if result.get("type") == "abort":
            raise RuntimeError(f"{domain}: flow aborted: {result.get('reason')}")
    if result.get("type") == "create_entry":
        print(f"  created entry: {result.get('title')}")
        return result
    raise RuntimeError(f"{domain}: flow ended without create_entry: {result}")


def main():
    desired = json.load(open(CONFIG_PATH))
    integrations = desired.get("integrations", [])
    print(f"desired integrations: {[i['domain'] for i in integrations]}")

    existing = list_entries()
    existing_by_domain = {}
    for entry in existing:
        existing_by_domain.setdefault(entry.get("domain"), []).append(entry)

    for integ in integrations:
        domain = integ["domain"]
        if existing_by_domain.get(domain):
            titles = [e.get("title") for e in existing_by_domain[domain]]
            print(f"ok {domain}: already configured ({titles})")
            continue
        if DRY_RUN:
            print(f"dry-run: would configure {domain}")
            continue
        run_flow(domain, integ.get("flow", []))


if __name__ == "__main__":
    main()
