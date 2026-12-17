#!/usr/bin/env python3
import base64
import json
import os
import ssl
import sys
import urllib.request

from websocket import create_connection  # websocket-client

NAMESPACE = os.environ.get("NAMESPACE", "home-assistant")
HA_URL = os.environ.get("HA_URL", "http://home-assistant.home-assistant.svc.cluster.local:8123").rstrip("/")
HA_WS_URL = HA_URL.replace("http://", "ws://").replace("https://", "wss://") + "/api/websocket"
HA_TOKEN = os.environ["HA_TOKEN"]
DRY_RUN = os.environ.get("DRY_RUN", "false").lower() == "true"
MANAGED_LABEL = os.environ.get("MANAGED_LABEL", "ha.petewall.net/managed-user=true")
PROTECTED_USERS = {u.strip() for u in os.environ.get("PROTECTED_USERS", "admin").split(",") if u.strip()}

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


def list_managed_secrets():
    label = MANAGED_LABEL.replace("=", "%3D")
    data = k8s_get(f"/api/v1/namespaces/{NAMESPACE}/secrets?labelSelector={label}")
    out = []
    for item in data.get("items", []):
        meta = item.get("metadata", {})
        ann = meta.get("annotations", {}) or {}
        raw = item.get("data", {}) or {}
        sec = {k: base64.b64decode(v).decode() for k, v in raw.items()}
        username = sec.get("username") or ann.get("ha.petewall.net/username")
        password = sec.get("password")
        if not username or not password:
            print(f"skip secret {meta.get('name')}: missing username/password", file=sys.stderr)
            continue
        groups = [g.strip() for g in ann.get("ha.petewall.net/groups", "system-users").split(",") if g.strip()]
        display_name = ann.get("ha.petewall.net/display-name", username)
        out.append({"username": username, "password": password, "groups": groups, "name": display_name, "secret": meta.get("name")})
    return out


class HAWS:
    def __init__(self):
        self.ws = create_connection(HA_WS_URL, timeout=30)
        first = json.loads(self.ws.recv())
        assert first["type"] == "auth_required"
        self.ws.send(json.dumps({"type": "auth", "access_token": HA_TOKEN}))
        auth = json.loads(self.ws.recv())
        if auth.get("type") != "auth_ok":
            raise RuntimeError(f"HA auth failed: {auth}")
        self.msg_id = 0

    def call(self, msg_type, **kwargs):
        self.msg_id += 1
        payload = {"id": self.msg_id, "type": msg_type, **kwargs}
        self.ws.send(json.dumps(payload))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == self.msg_id:
                if not msg.get("success"):
                    raise RuntimeError(f"HA WS error for {msg_type}: {msg.get('error')}")
                return msg.get("result")

    def close(self):
        self.ws.close()


def main():
    desired = {u["username"]: u for u in list_managed_secrets()}
    print(f"desired managed users: {sorted(desired)}")

    ha = HAWS()
    try:
        users = ha.call("config/auth/list")
        users_by_username = {u["username"]: u for u in users if u.get("username")}

        # Create or update desired users.
        for username, spec in desired.items():
            user = users_by_username.get(username)
            if not user:
                print(f"create user {username}")
                if not DRY_RUN:
                    created = ha.call(
                        "config/auth/create",
                        name=spec["name"],
                        group_ids=spec["groups"],
                        local_only=False,
                    )
                    user_id = created["user"]["id"] if isinstance(created, dict) and "user" in created else created["id"]
                    ha.call(
                        "config/auth_provider/homeassistant/create",
                        user_id=user_id,
                        username=username,
                        password=spec["password"],
                    )
                # Next run will converge any drift.
                continue

            if user.get("system_generated") or user.get("is_owner"):
                print(f"skip protected/system user {username}")
                continue

            updates = {}
            if not user.get("is_active"):
                updates["is_active"] = True
            if sorted(user.get("group_ids", [])) != sorted(spec["groups"]):
                updates["group_ids"] = spec["groups"]
            if user.get("name") != spec["name"]:
                updates["name"] = spec["name"]
            if updates:
                print(f"update user {username}: {updates}")
                if not DRY_RUN:
                    ha.call("config/auth/update", user_id=user["id"], **updates)

            print(f"set password {username}")
            if not DRY_RUN:
                ha.call("config/auth_provider/homeassistant/admin_change_password", user_id=user["id"], password=spec["password"])

        # Lock unmanaged local users (never delete).
        for user in users:
            username = user.get("username")
            if not username or user.get("system_generated") or user.get("is_owner"):
                continue
            if username in PROTECTED_USERS or username in desired:
                continue
            if user.get("is_active"):
                print(f"lock unmanaged user {username}")
                if not DRY_RUN:
                    ha.call("config/auth/update", user_id=user["id"], is_active=False)
            else:
                print(f"unmanaged user already locked: {username}")
    finally:
        ha.close()


if __name__ == "__main__":
    main()
