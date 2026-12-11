import json
import requests

BASE = "http://localhost:8010/api/v1"
PW = "Password123!"


def login(e):
    return requests.post(f"{BASE}/auth/login", json={"email": e, "password": PW}, timeout=20).json()["token"]


STU = login("rahul.verma@stmarys.edu")
HS = {"Authorization": f"Bearer {STU}"}

cr = requests.post(f"{BASE}/student/consent", headers=HS,
                   json={"scopes": ["recording", "training_data", "outcome_sharing",
                                    "notifications", "ai_explanation"]},
                   timeout=30)
print("consent:", cr.status_code, cr.text[:160])

profs = requests.get(f"{BASE}/student/profiles", headers=HS, timeout=30).json()
pid = [p for p in profs if "Accenture" in (p.get("name") or "")][0]["id"]
att = requests.post(f"{BASE}/student/attempts", json={"profile_id": pid}, headers=HS, timeout=60)
print("start:", att.status_code, att.text[:160])
if att.status_code not in (200, 201):
    aid = requests.get(f"{BASE}/student/attempts/resume", headers=HS, timeout=30).json().get("attempt_id")
else:
    aid = att.json().get("attempt_id")
print("attempt:", aid)
r = requests.get(f"{BASE}/student/attempts/{aid}/runner", headers=HS, timeout=60)
d = r.json()
items = d["items"]
print(f"items={len(items)}")

from collections import OrderedDict
secs = OrderedDict()
for it in items:
    secs.setdefault(it.get("section_title") or "?", []).append(it)

for name, its in secs.items():
    audio = [i for i in its if i.get("has_prompt_audio")]
    withq = [i for i in its if (i.get("question") or "").strip()]
    withopts = [i for i in its if i.get("options")]
    withstim = [i for i in its if (i.get("stimulus_text") or "").strip()]
    withpass = [i for i in its if i.get("passage_ref")]
    print(f"\n[{name}] n={len(its)} audio={len(audio)} question_text={len(withq)} options={len(withopts)} stimulus={len(withstim)} passage_ref={len(withpass)}")
    for i in its[:3]:
        print(f"   tt={str(i.get('task_type')):18s} mode={str(i.get('response_mode')):12s} audio={i.get('has_prompt_audio')} "
              f"q={str(i.get('question'))[:45]!r} stim={str(i.get('stimulus_text'))[:35]!r} opts={len(i.get('options') or [])}")
