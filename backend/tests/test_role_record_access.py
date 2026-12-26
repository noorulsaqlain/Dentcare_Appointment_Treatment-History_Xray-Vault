from bson import ObjectId

from app.services.record_access import get_assigned_patient_ids, patient_scope, record_id_values


def test_patient_scope_limits_dentists_to_assigned_records():
    dentist_id = "60d5ec49f1b2c82e88a67891"
    query = patient_scope({"id": dentist_id, "role": "dentist", "clinicId": "60d5ec49f1b2c82e88a67890"})
    assert query["$and"][1]["$or"] == [
        {"assignedDentist": {"$in": [dentist_id, ObjectId(dentist_id)]}},
        {"careTeam": {"$in": [dentist_id, ObjectId(dentist_id)]}},
    ]


def test_patient_scope_fails_closed_when_clinic_or_dentist_id_is_missing():
    no_clinic = patient_scope({"id": "60d5ec49f1b2c82e88a67891", "role": "dentist"})
    no_dentist = patient_scope({"role": "dentist", "clinicId": "60d5ec49f1b2c82e88a67890"})
    assert no_clinic["$and"][0]["$and"][1]["_id"]["$exists"] is False
    assert no_dentist["$and"][1]["_id"]["$exists"] is False


def test_record_id_values_support_legacy_and_objectid_references():
    value = "60d5ec49f1b2c82e88a67891"
    assert record_id_values(value) == [value, ObjectId(value)]
    assert record_id_values("clerk-user-id") == ["clerk-user-id"]
    assert record_id_values(None) == []


async def test_assigned_patient_ids_use_the_patient_scope(mock_db):
    clinic_id = ObjectId("60d5ec49f1b2c82e88a67890")
    dentist_id = ObjectId("60d5ec49f1b2c82e88a22222")
    assigned_id = ObjectId()
    unassigned_id = ObjectId()
    await mock_db.patients.insert_one({"_id": assigned_id, "clinicId": clinic_id, "assignedDentist": dentist_id})
    await mock_db.patients.insert_one({"_id": unassigned_id, "clinicId": clinic_id})
    ids = await get_assigned_patient_ids(
        mock_db,
        {"id": str(dentist_id), "role": "dentist", "clinicId": str(clinic_id)},
    )
    assert ids == [assigned_id]
