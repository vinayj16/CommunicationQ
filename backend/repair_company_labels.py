"""One-time repair: one spelling for the general bank.

Sets carried ``company: "general"`` while the engine wrote ``""`` and practice
looked for ``""``. A student with no sitting already open got "No reading sets
are active yet" for a bank of ten. The read path now accepts either spelling;
this makes the stored value match the one the engine writes, so the two cannot
drift again.

Only the exact stray labels are touched -- ``General``, ``GENERAL``, ``general``
and ``general_practice``. A real company is never shortened to empty.
"""
import asyncio
import sys

sys.path.insert(0, ".")
from app.db import control_db  # noqa: E402

STRAY = ["general", "General", "GENERAL", "general_practice", "General (All)"]


async def main(apply: bool) -> None:
    db = control_db()
    before = await db.question_sets.count_documents({"company": {"$in": STRAY}})
    print(f"sets carrying a stray general label: {before}  (apply={apply})")
    for label in STRAY:
        n = await db.question_sets.count_documents({"company": label})
        if n:
            print(f"  {label!r}: {n}")

    if not apply:
        print("\n(dry run — pass --apply to write)")
        return

    result = await db.question_sets.update_many(
        {"company": {"$in": STRAY}}, {"$set": {"company": ""}})
    print(f"normalised: {result.modified_count}")

    left = await db.question_sets.count_documents({"company": {"$in": STRAY}})
    print(f"stray labels left: {left}")
    print("active sets by company now:",
          await db.question_sets.count_documents({"status": "active", "company": ""}),
          "(general)")


if __name__ == "__main__":
    asyncio.run(main("--apply" in sys.argv))
