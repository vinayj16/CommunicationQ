import requests
spec = requests.get("http://localhost:8010/openapi.json", timeout=30).json()
paths = sorted(spec["paths"].keys())
for p in paths:
    if any(k in p for k in ["report", "set", "prompt-audio", "readiness", "practice", "attempts"]):
        methods = ",".join(sorted(m.upper() for m in spec["paths"][p]))
        print(f"{methods:18s} {p}")
