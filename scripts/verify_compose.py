import json
import secrets
import subprocess
import time
import uuid
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

BASE = "http://127.0.0.1:8001"
RUN_ID = uuid.uuid4().hex[:12]
PASSWORD = secrets.token_hex(16)


def request(method, path, data=None, token=None, expected=200):
    headers = {"Content-Type": "application/json"}

    if token:
        headers["Authorization"] = f"Bearer {token}"

    body = json.dumps(data).encode() if data is not None else None

    req = Request(
        BASE + path,
        data=body,
        headers=headers,
        method=method
    )

    try:
        with urlopen(req, timeout=15) as response:
            status = response.status
            content = response.read()
    except HTTPError as response:
        status = response.code
        content = response.read()

    if status != expected:
        raise AssertionError(
            f"{method} {path}: expected {expected}, got {status}"
        )

    print(
        f"PASS {method} {path} -> HTTP {status}",
        flush=True
    )

    return json.loads(content) if content else None


def wait_until_ready():
    for _ in range(60):
        try:
            result = request("GET", "/health")
            if result.get("database") == "connected":
                return
        except (URLError, AssertionError, OSError):
            pass
        time.sleep(2)

    raise RuntimeError("Application did not become ready")


def compose(*args):
    subprocess.run(
        ["docker", "compose", *args],
        check=True
    )


print("=== COMPOSE INTEGRATION TEST ===", flush=True)
print("Run ID:", RUN_ID, flush=True)

wait_until_ready()

alice = {
    "username": f"alice_{RUN_ID}",
    "email": f"alice_{RUN_ID}@example.test",
    "password": PASSWORD
}

bob = {
    "username": f"bob_{RUN_ID}",
    "email": f"bob_{RUN_ID}@example.test",
    "password": PASSWORD
}

print("\n=== REGISTRATION ===", flush=True)

alice_user = request(
    "POST", "/register", alice, expected=201
)

request("POST", "/register", bob, expected=201)

print("\n=== JWT LOGIN ===", flush=True)

alice_token = request("POST", "/login", {
    "username": alice["username"],
    "password": PASSWORD
})["access_token"]

bob_token = request("POST", "/login", {
    "username": bob["username"],
    "password": PASSWORD
})["access_token"]

me = request("GET", "/users/me", token=alice_token)
assert me["id"] == alice_user["id"]

print("\n=== CREATE CASE ===", flush=True)

title = f"Persistence verification {RUN_ID}"

record = request(
    "POST",
    "/cases",
    {
        "title": title,
        "description": "Docker Compose persistence test",
        "status": "open"
    },
    token=alice_token,
    expected=201
)

case_id = record["id"]

assert record["owner_id"] == alice_user["id"]

print("Created case ID:", case_id, flush=True)

print("\n=== OWNERSHIP VERIFICATION ===", flush=True)

request(
    "GET",
    f"/cases/{case_id}",
    token=alice_token
)

request(
    "GET",
    f"/cases/{case_id}",
    token=bob_token,
    expected=404
)

print("\n=== CONTAINER TEARDOWN ===", flush=True)

compose("down")

print("\n=== CONTAINER RECREATION ===", flush=True)

compose("up", "-d", "--wait")

wait_until_ready()

print("\n=== PERSISTENCE VERIFICATION ===", flush=True)

restored = request(
    "GET",
    f"/cases/{case_id}",
    token=alice_token
)

assert restored["id"] == case_id
assert restored["title"] == title
assert restored["owner_id"] == alice_user["id"]

print("PASS: Original JWT remains valid.", flush=True)
print("PASS: Original case record persists.", flush=True)

print("\n=== FINAL RESULT ===", flush=True)
print(f"Record ID: {case_id}", flush=True)
print(f"Record title: {title}", flush=True)
print("ALL INTEGRATION CHECKS PASSED", flush=True)
