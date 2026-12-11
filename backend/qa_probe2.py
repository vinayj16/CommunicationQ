import json
import requests

BASE = "http://localhost:8010/api/v1"
PW = "Password123!"


def login(e):
    return requests.post(f"{BASE}/auth/login", json={"email": e, "password": PW}, timeout=20).json()["token"]


STU = login("priya.sharma@stmarys.edu")
TEN = login("admin@stmarys.edu")
HS = {"Authorization": f"Bearer {STU}"}
HT = {"Authorization": f"Bearer {TEN}"}

# find a company exam profile (Accenture) and run it
profs = requests.get(f"{BASE}/student/profiles", headers=HS, timeout=30).json()
print("profiles:", [(p.get("id"), p.get("name"), p.get("code")) for p in profs][:6])

for p in profs:
    if "Accenture" in (p.get("name") or ""):
        pid = p.get("id")
        print("\n>>> starting", p.get("name"), pid)
        r = requests.post(f"{BASE}/student/attempts", json={"profile_id": pid}, headers=HS, timeout=60)
        print("start:", r.status_code, r.text[:200])
        if r.status_code not in (200, 201):
            break
        aid = r.json().get("attempt_id")
        r2 = requests.get(f"{BASE}/student/attempts/{aid}/runner", headers=HS, timeout=60)
        print("runner:", r2.status_code)
        if r2.status_code == 200:
            d = r2.json()
            print("top keys:", sorted(d.keys()))
            for k in d:
                if k == "items":
                    print(f"  items: {len(d[k])}")
                    if d[k]:
                        print("  item keys:", sorted(d[k][0].keys()))
                        print("  item0:", json.dumps(d[k][0], default=str)[:600])
                elif isinstance(d[k], list):
                    print(f"  {k}: list[{len(d[k])}]")
                else:
                    print(f"  {k}: {str(d[k])[:120]}")
        break

print("\n=== tenant readiness ===")
r = requests.get(f"{BASE}/tenant/readiness", headers=HT, timeout=60)
print(r.status_code, r.text[:400])
