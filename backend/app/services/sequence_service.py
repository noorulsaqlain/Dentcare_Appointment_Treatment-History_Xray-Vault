import re
from typing import Any

from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError
from pymongo.asynchronous.database import AsyncDatabase


async def next_daily_identifier(
    db: AsyncDatabase,
    collection: Any,
    clinic_id: str,
    field: str,
    prefix: str,
    date_part: str,
    counter_kind: str,
) -> str:
    """Allocate a per-clinic/day identifier without colliding with legacy rows."""
    sequence_id = f"{counter_kind}:{clinic_id}:{date_part}"
    existing_counter = await db.sequences.find_one({"_id": sequence_id})
    if not existing_counter:
        label_prefix = f"{prefix}-{date_part}-"
        clinic_values = [clinic_id]
        if ObjectId.is_valid(str(clinic_id)):
            clinic_values.append(ObjectId(str(clinic_id)))
        legacy_rows = await collection.find(
            {
                "clinicId": {"$in": clinic_values},
                field: {"$regex": f"^{re.escape(label_prefix)}[0-9]+$"},
            }
        ).to_list(length=None)
        highest = 0
        for legacy in legacy_rows:
            match = re.search(r"([0-9]+)$", str(legacy.get(field, "")))
            if match:
                highest = max(highest, int(match.group(1)))
        try:
            await db.sequences.update_one(
                {"_id": sequence_id},
                {"$setOnInsert": {"value": highest}},
                upsert=True,
            )
        except DuplicateKeyError:
            # A concurrent request initialized this daily sequence first.
            pass

    try:
        counter = await db.sequences.find_one_and_update(
            {"_id": sequence_id},
            {"$inc": {"value": 1}},
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )
    except DuplicateKeyError:
        # Another first allocator created the unique sequence document.
        counter = await db.sequences.find_one_and_update(
            {"_id": sequence_id},
            {"$inc": {"value": 1}},
            return_document=ReturnDocument.AFTER,
        )
    if not counter or not isinstance(counter.get("value"), int):
        raise RuntimeError(f"Unable to allocate {counter_kind} sequence")
    return f"{prefix}-{date_part}-{counter['value']:04d}"
