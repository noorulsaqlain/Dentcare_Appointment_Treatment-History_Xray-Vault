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


def patient_scope(user: Dict[str, Any], query: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Clinic scope plus assignment scope for patient records.

    Dentists must be explicitly assigned to a patient before they can read or
    change that patient's chart. Support both historical string references and
    ObjectId references while old records are being migrated.
    """
    scoped = clinic_scope(user, query)
    if user.get("role") != "dentist":
        return scoped

    user_id = str(user.get("id") or "")
    if not ObjectId.is_valid(user_id):
        return {"$and": [scoped, {"_id": {"$exists": False}}]}

    dentist_ids: list[Any] = [user_id, ObjectId(user_id)]
    return {"$and": [scoped, {"$or": [
        {"assignedDentist": {"$in": dentist_ids}}, {"careTeam": {"$in": dentist_ids}}
    ]}]}


def record_id_values(value: Any) -> list[Any]:
    """Return ObjectId/string alternatives for a stored reference."""
    if value is None:
        return []
    raw = str(value)
    values: list[Any] = [raw]
    if ObjectId.is_valid(raw):
        values.append(ObjectId(raw))
    return values


async def get_assigned_patient_ids(db: AsyncDatabase, user: Dict[str, Any]) -> list[Any]:
    """Return patient ids visible to a dentist, or all clinic ids for staff."""
    patients = await db.patients.find(patient_scope(user), {"_id": 1}).to_list(length=10000)
    return [patient["_id"] for patient in patients]


def belongs_to_clinic(record: Dict[str, Any], user: Dict[str, Any]) -> bool:
    clinic_id = user.get("clinicId")
    return bool(clinic_id and record.get("clinicId") and str(record["clinicId"]) == str(clinic_id))


async def get_linked_patient(db: AsyncDatabase, user: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Finds the patient record linked to an authenticated patient account."""
    if not user.get("clinicId"):
        return None
    clerk_user_id = str(user.get("clerkId") or "").strip()
    if clerk_user_id:
        return await db.patients.find_one(clinic_scope(user, {"clerkUserId": clerk_user_id}))

    clauses = []
    email = str(user.get("email") or "").strip()
    user_id = str(user.get("id") or "")
    if ObjectId.is_valid(user_id):
        clauses.extend([{"userId": ObjectId(user_id)}, {"userId": user_id}])
    if not clauses and email:
        clauses.append({"email": {"$regex": f"^{re.escape(email)}$", "$options": "i"}})
    if not clauses:
        return None
    return await db.patients.find_one(clinic_scope(user, {"$or": clauses}))


def is_same_record_id(left: Any, right: Any) -> bool:
    return bool(left is not None and right is not None and str(left) == str(right))
