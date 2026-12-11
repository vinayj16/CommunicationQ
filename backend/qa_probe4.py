import json, requests

BASE = "http://localhost:8010/api/v1"
PW = "Password123!"


def login(e):
    return requests.post(f"{BASE}/auth/login", json={"email": e, "password": PW}, timeout=20).json()["token"]


STU = login("priya.sharma@stmarys.edu")
HS = {"Authorization": f"Bearer {STU}"}
atts = requests.get(f"{BASE}/student/attempts", headers=HS, timeout=30).json()
atts = atts if isinstance(atts, list) else atts.get("attempts", [])
open_ = [a for a in atts if a.get("status") in ("in_progress", "started", "open")]
print("open attempts:", [(a.get("id") or a.get("attempt_id"), a.get("status")) for a in open_][:5])
aid = (open_[0].get("id") or open_[0].get("attempt_id")) if open_ else None
print("using", aid)
d = requests.get(f"{BASE}/student/attempts/{aid}/runner", headers=HS, timeout=60).json()

for label in ("Speaking", "Listening"):
    for it in d["items"]:
        if (it.get("section_title") or "") == label:
            print(f"\n=== {label} item ===")
            print(json.dumps(it, indent=1, default=str)[:1300])
            break
