import asyncio, sys
from collections import Counter
sys.path.insert(0, ".")
from app.db import control_db

PLACEHOLDER_BODY = "this is a passage about"


def is_ph_passage(d):
    return PLACEHOLDER_BODY in str(d.get("body") or "").lower()[:80] \
        or str(d.get("title") or "").lower().startswith("test ")


async def main():
    db = control_db()

    rp = await db.reading_passages.find().to_list(3000)
    ph = [x for x in rp if is_ph_passage(x)]
    print(f"reading_passages: total={len(rp)} placeholder={len(ph)} real={len(rp)-len(ph)}")
    ph_ids = {str(x["_id"]) for x in ph}

    qi = await db.quiz_items.find().to_list(20000)
    rc = [x for x in qi if x.get("category") == "reading_comprehension"]
    rc_ph = [x for x in rc if str(x.get("passage_id") or "") in ph_ids]
    rc_stem_ph = [x for x in rc if str(x.get("stem", "")).startswith("Question ")]
    print(f"reading_comprehension: total={len(rc)} on-placeholder-passage={len(rc_ph)} placeholder-stem={len(rc_stem_ph)}")
    real_rc = [x for x in rc if x not in rc_ph and x not in rc_stem_ph]
    print(f"  clean reading questions: {len(real_rc)}")
    print("  clean by company:", dict(Counter(x.get("company") or "(general)" for x in real_rc)))

    # listening
    lp = await db.listening_passages.find().to_list(3000)
    lp_ph = [x for x in lp if is_ph_passage(x) or "this is a passage" in str(x.get("transcript") or "").lower()[:80]]
    print(f"\nlistening_passages: total={len(lp)} placeholder={len(lp_ph)}")
    ac = [x for x in qi if x.get("category") == "audio_comprehension"]
    ac_ph = [x for x in ac if str(x.get("stem", "")).startswith("Question ")]
    print(f"audio_comprehension: total={len(ac)} placeholder-stem={len(ac_ph)}")
    print("  clean by company:", dict(Counter(x.get("company") or "(general)" for x in ac if x not in ac_ph)))

    print("\n=== all quiz categories, clean counts ===")
    for cat in sorted({x.get("category") for x in qi}):
        rows = [x for x in qi if x.get("category") == cat]
        phq = [x for x in rows if str(x.get("stem", "")).startswith("Question ")
               or str(x.get("passage_id") or "") in ph_ids]
        print(f"  {str(cat):26s} total={len(rows):5d} clean={len(rows)-len(phq):5d}")

    print("\n=== sets referencing placeholder questions ===")
    ph_qids = [str(x["_id"]) for x in (rc_ph + ac_ph)]
    n = await db.question_sets.count_documents(
        {"status": "active", "question_ids": {"$in": ph_qids}})
    print(f"  active sets touching placeholder questions: {n}")
    for mod in ["reading", "listening", "quiz"]:
        c = await db.question_sets.count_documents(
            {"status": "active", "module": mod, "question_ids": {"$in": ph_qids}})
        print(f"    {mod}: {c}")

asyncio.run(main())
