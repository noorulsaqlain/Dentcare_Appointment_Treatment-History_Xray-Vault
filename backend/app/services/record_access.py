import re
from typing import Any, Dict, Optional
from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase


def clinic_scope(user: Dict[str, Any], query: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Return a query constrained to the signed-in user's clinic.

    A missing clinic assignment fails closed: persisted Mongo documents always
    have an _id, so the returned predicate cannot match a record.
    """
    scoped = dict(query or {})
    clinic_id = user.get("clinicId")
    if not clinic_id:
        return {"$and": [scoped, {"_id": {"$exists": False}}]}
    clinic_values = [clinic_id]
    if ObjectId.is_valid(str(clinic_id)):
        clinic_values.append(ObjectId(str(clinic_id)))
    scoped["clinicId"] = {"$in": clinic_values}
    return scoped


def belongs_to_clinic(record: Dict[str, Any], user: Dict[str, Any]) -> bool:
    clinic_id = user.get("clinicId")
    return bool(clinic_id and record.get("clinicId") and str(record["clinicId"]) == str(clinic_id))


async def get_linked_patient(db: AsyncDatabase, user: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Finds the patient record linked to an authenticated patient account."""
    clauses = []
    email = str(user.get("email") or "").strip()
    if email:
        clauses.append({"email": {"$regex": f"^{re.escape(email)}$", "$options": "i"}})
    user_id = str(user.get("id") or "")
    if ObjectId.is_valid(user_id):
        clauses.extend([{"userId": ObjectId(user_id)}, {"userId": user_id}])
    if not clauses or not user.get("clinicId"):
        return None
    return await db.patients.find_one(clinic_scope(user, {"$or": clauses}))


def is_same_record_id(left: Any, right: Any) -> bool:
    return bool(left is not None and right is not None and str(left) == str(right))
