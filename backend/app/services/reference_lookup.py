"""Load related records in batches for list responses."""

from bson import ObjectId


def reference_ids(records, *fields):
    return {
        value for record in records
        if isinstance(value := next((record.get(field) for field in fields if record.get(field)), None), ObjectId)
    }


async def load_reference_map(collection, ids, scope, projection):
    if not ids:
        return {}
    query = {"$and": [scope, {"_id": {"$in": list(ids)}}]}
    records = await collection.find(query, projection).to_list(length=len(ids))
    return {record["_id"]: record for record in records}
