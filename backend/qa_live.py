"""Temporary live QA: every role, every practice skill, exam flow, audio."""
import json
import requests

BASE = "http://localhost:8010/api/v1"
PW = "Password123!"
ok = fail = 0
problems = []


def check(label, cond, detail=""):
    global ok, fail
    if cond:
        ok += 1
        print(f"  [OK ] {label} {detail}")
    else:
        fail += 1
        problems.append(label)
        print(f"  [FAIL] {label} {detail}")


def login(email):
    r = requests.post(f"{BASE}/auth/login", json={"email": email, "password": PW}, timeout=20)
    if r.status_code != 200:
        return None
    return r.json().get("token")


SUPER = login("super@platform.com")
TADMIN = login("admin@stmarys.edu")
STU = login("aarav.reddy@stmarys.edu")
print(f"tokens: super={bool(SUPER)} tenant={bool(TADMIN)} student={bool(STU)}")
H_SUPER = {"Authorization": f"Bearer {SUPER}"}
H_STU = {"Authorization": f"Bearer {STU}"}
H_TEN = {"Authorization": f"Bearer {TADMIN}"}

print("\n=== PRACTICE SET ROTATION (student) ===")
for skill, path in [("reading", "reading"), ("listening", "listening"),
                    ("writing", "writing"), ("speaking", "practice/speaking")]:
    r = requests.get(f"{BASE}/student/{path}/set/next", headers=H_STU, timeout=30)
    check(f"{skill} /set/next", r.status_code == 200, f"-> {r.status_code}")
    if r.status_code != 200:
        print("      ", r.text[:200])
        continue
    d = r.json()
    qs = d.get("questions") or []
    print(f"       set={d.get('set_number')} sitting={str(d.get('sitting_id'))[:8]} questions={len(qs)} resumed={d.get('resumed')}")
    check(f"{skill} set has 10 questions", len(qs) == 10, f"({len(qs)})")
    if skill in ("reading", "listening"):
        with_passage = [q for q in qs if q.get("passage")]
        check(f"{skill} questions carry passage", len(with_passage) == len(qs),
              f"({len(with_passage)}/{len(qs)})")
        for q in qs[:2]:
            print(f"        pos={q.get('position')} opts={len(q.get('options') or [])} stem={str(q.get('stem'))[:45]!r}")
    if skill == "speaking":
        kinds = {}
        for q in qs:
            kinds[q.get("task_type") or q.get("kind")] = kinds.get(q.get("task_type") or q.get("kind"), 0) + 1
        print("        task types:", kinds)
        audio = [q for q in qs if q.get("audio_key") or q.get("audio_url")]
        print(f"        with audio: {len(audio)}/10")

print("\n=== EXAM FLOW (student) ===")
r = requests.get(f"{BASE}/student/profiles", headers=H_STU, timeout=30)
check("GET /student/profiles", r.status_code == 200)
profiles = r.json() if r.status_code == 200 else []
print(f"       profiles: {[(p.get('code'), p.get('name')) for p in profiles]}")
if profiles:
    pid = profiles[0].get("id") or profiles[0].get("_id")
    r = requests.post(f"{BASE}/student/attempts", json={"profile_id": pid}, headers=H_STU, timeout=40)
    check("POST /student/attempts", r.status_code in (200, 201), f"-> {r.status_code} {r.text[:150]}")
    if r.status_code in (200, 201):
        att = r.json()
        aid = att.get("id") or att.get("attempt_id")
        r2 = requests.get(f"{BASE}/student/attempts/{aid}/runner", headers=H_STU, timeout=40)
        check("GET runner", r2.status_code == 200, f"-> {r2.status_code} {r2.text[:150]}")
        if r2.status_code == 200:
            run = r2.json()
            secs = run.get("sections") or []
            print(f"       profile={run.get('profile', {}).get('code')} sections={len(secs)} items={len(run.get('items') or [])}")
            for s in secs:
                items = s.get("items") or []
                print(f"         {s.get('title'):22s} {len(items)} items")
            # audio presence
            audio_items = [i for i in (run.get("items") or []) if i.get("audio_key")]
            print(f"       items with audio: {len(audio_items)}")

print("\n=== SUPERADMIN SETS ===")
for module in ["reading", "listening", "writing", "speaking", "quiz"]:
    r = requests.get(f"{BASE}/platform/sets", params={"module": module, "company": "general"},
                     headers=H_SUPER, timeout=40)
    if r.status_code != 200:
        check(f"sets {module}", False, f"-> {r.status_code} {r.text[:120]}")
        continue
    d = r.json()
    rows = d if isinstance(d, list) else d.get("sets", [])
    bad = [s for s in rows if (s.get("question_count") or 0) != 10]
    check(f"sets {module} general", len(rows) > 0 and not bad,
          f"n={len(rows)} bad={len(bad)}")
    if rows:
        sid = rows[0].get("id")
        rd = requests.get(f"{BASE}/platform/sets/{sid}", headers=H_SUPER, timeout=40)
        if rd.status_code == 200:
            dd = rd.json()
            qs = dd.get("questions") or []
            filled = [q for q in qs if not q.get("missing")]
            with_label = [q for q in filled if q.get("label")]
            print(f"       detail {dd.get('set_number')}: questions={len(qs)} filled={len(filled)} labelled={len(with_label)} missing={dd.get('missing_count')}")
            if filled:
                q0 = filled[0]
                print(f"        q1 keys={sorted(q0.keys())}")
                print(f"        label={str(q0.get('label'))[:60]!r} options={len(q0.get('options') or [])} correct={q0.get('correct_index')}")

print("\n=== AUDIO BANK ===")
r = requests.get(f"{BASE}/platform/prompt-audio", headers=H_SUPER, timeout=30)
check("GET /platform/prompt-audio", r.status_code == 200, f"-> {r.status_code}")
if r.status_code == 200:
    d = r.json()
    rows = d if isinstance(d, list) else d.get("clips", [])
    print(f"       clips={len(rows)}")
    if rows:
        key = rows[0].get("key") or rows[0].get("audio_key")
        print(f"       sample key={key}")
        ra = requests.get(f"{BASE}/platform/prompt-audio/{key}", headers=H_SUPER, timeout=30)
        check("download one clip", ra.status_code == 200 and len(ra.content) > 1000,
              f"-> {ra.status_code} bytes={len(ra.content)}")

print("\n=== RESULTS / REPORTS ===")
r = requests.get(f"{BASE}/student/attempts", headers=H_STU, timeout=40)
check("GET /student/attempts", r.status_code == 200)
if r.status_code == 200:
    atts = r.json()
    atts = atts if isinstance(atts, list) else atts.get("attempts", [])
    print(f"       attempts={len(atts)}")
    scored = [a for a in atts if a.get("status") in ("scored", "evaluated")]
    if scored:
        aid = scored[0].get("id") or scored[0].get("attempt_id")
        rr = requests.get(f"{BASE}/student/attempts/{aid}/report", headers=H_STU, timeout=60)
        check("GET report", rr.status_code == 200, f"-> {rr.status_code}")
        rp = requests.get(f"{BASE}/student/attempts/{aid}/report.pdf", headers=H_STU, timeout=90)
        check("GET report pdf", rp.status_code == 200 and rp.content[:4] == b"%PDF",
              f"-> {rp.status_code} bytes={len(rp.content)}")

r = requests.get(f"{BASE}/tenant/results", headers=H_TEN, timeout=40)
check("GET /tenant/results", r.status_code == 200, f"-> {r.status_code}")
r = requests.get(f"{BASE}/tenant/readiness", headers=H_TEN, timeout=40)
check("GET /tenant/readiness", r.status_code == 200, f"-> {r.status_code} {r.text[:200]}")
r = requests.get(f"{BASE}/platform/reviews", headers=H_SUPER, timeout=30)
check("GET /platform/reviews", r.status_code == 200, f"-> {r.status_code}")
r = requests.get(f"{BASE}/tenant/reviews", headers=H_TEN, timeout=30)
check("GET /tenant/reviews", r.status_code == 200, f"-> {r.status_code}")

print(f"\n=== SUMMARY: {ok} passed, {fail} failed ===")
for p in problems:
    print("  FAILED:", p)
