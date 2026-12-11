"""One-time repair: withdraw contentless task items and repair the sets that held them.

150 task items were imported with an empty ``prompt_text`` and an empty
``reference_text``, and published. The selector served them, so a candidate
could be asked to speak about nothing -- the runner had no words to show.

This does two things, in order:

1. Every contentless published task item is archived, so selection can never
   serve it again. The rows stay: 39 historical responses point at them and a
   report that cannot resolve its own response is worse than a wasted row.

2. The speaking sets that held one are refilled from the live speaking bank --
   same company, published, non-empty, not already spoken for by another live
   set. A set that cannot reach ten valid questions is deactivated rather than
   left live: a nine-question set is a broken set.

Idempotent: re-running finds nothing empty to archive and every active set
already valid.
"""
import asyncio
import sys

sys.path.insert(0, ".")
from app.db import control_db  # noqa: E402

EMPTY = {"$or": [{"prompt_text": ""}, {"prompt_text": None}]}
CONTENTLESS = {"$and": [EMPTY, {"$or": [{"reference_text": ""}, {"reference_text": None}]}]}


SPEAKING_TYPES = {"open_response", "read_aloud", "short_answer", "story_retell",
                  "sentence_build", "repeat_sentence", "repeat", "listen_and_repeat",
                  "read_words", "spoken_completion", "spoken_correction"}


def contentless(doc: dict) -> bool:
    return not (str(doc.get("prompt_text") or "").strip()
                or str(doc.get("reference_text") or "").strip())


async def main(apply: bool) -> None:
    db = control_db()

    bad = [d for d in await db.task_items.find(CONTENTLESS).to_list(500) if contentless(d)]
    bad_ids = [str(d["_id"]) for d in bad]
    print(f"contentless task items: {len(bad_ids)}  (apply={apply})")

    affected = await db.question_sets.find(
        {"question_ids": {"$in": bad_ids}}).to_list(200)
    live = [s for s in affected if s.get("status") == "active"]
    print(f"sets holding them: {len(affected)}  of which active: {len(live)}")

    # Free questions per company, so refills never steal from another set.
    taken = set()
    for s in await db.question_sets.find({"status": "active", "module": "speaking"}).to_list(5000):
        taken.update(str(x) for x in (s.get("question_ids") or []))
    taken -= set(bad_ids)

    # Any speaking task type will do: a company round mixes read aloud, repeat,
    # short answer, story retell and sentence build, and they are all speaking.
    # Restricting the refill to open_response only was what left six sets one
    # question short of ten.
    bank = [d for d in await db.task_items.find(
        {"status": "published"}).to_list(5000)
        if not contentless(d)
        and str(d.get("task_type") or "") in SPEAKING_TYPES]

    def free_for(company: str) -> list[str]:
        out = []
        for d in bank:
            i = str(d["_id"])
            co = str(d.get("company") or "").strip().lower()
            want = (company or "").strip().lower()
            if i in taken:
                continue
            if co and want and co != want:
                continue
            out.append(i)
        return out

    planned = []
    for s in live:
        ids = [str(x) for x in (s.get("question_ids") or [])]
        empty_here = [i for i in ids if i in set(bad_ids)]
        if not empty_here:
            continue
        pool = free_for(s.get("company") or "")
        need = len(empty_here)
        if len(pool) < need:
            planned.append((s, None, need, len(pool), "deactivate"))
            continue
        fill = pool[:need]
        for f in fill:
            taken.add(f)
        new_ids = [f if i in set(bad_ids) else i for i in ids]
        # Replace in place, preserving order and the exact ten.
        it = iter(fill)
        new_ids = [next(it) if i in set(bad_ids) else i for i in ids]
        planned.append((s, new_ids, need, len(pool), "refill"))

    print("\nplan:")
    for s, new_ids, need, avail, how in planned:
        print(f"  {s.get('set_number'):14s} {s.get('company') or '(general)':14s} "
              f"empty={need} available={avail} -> {how}")
    if not apply:
        print("\n(dry run — pass --apply to write)")
        return

    n = await db.task_items.update_many(
        {"_id": {"$in": bad_ids}}, {"$set": {"status": "archived"}})
    print(f"\narchived task items: {n.modified_count}")

    refilled = deactivated = 0
    for s, new_ids, need, avail, how in planned:
        if how == "refill" and new_ids:
            await db.question_sets.update_one(
                {"_id": s["_id"]},
                {"$set": {"question_ids": new_ids, "question_count": len(new_ids)}})
            refilled += 1
        else:
            await db.question_sets.update_one(
                {"_id": s["_id"]}, {"$set": {"status": "inactive"}})
            deactivated += 1
    print(f"refilled sets: {refilled}  deactivated sets: {deactivated}")

    # Verify.
    left = [d for d in await db.task_items.find(CONTENTLESS).to_list(500)]
    print(f"contentless items left: {len(left)}")
    bad_still = 0
    for s in await db.question_sets.find({"status": "active"}).to_list(5000):
        ids = [str(x) for x in (s.get("question_ids") or [])]
        if any(i in set(bad_ids) for i in ids):
            bad_still += 1
    print(f"active sets still holding a withdrawn item: {bad_still}")


if __name__ == "__main__":
    asyncio.run(main("--apply" in sys.argv))
