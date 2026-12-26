from datetime import datetime, timezone
from unittest.mock import AsyncMock, Mock

import pytest
from bson import ObjectId

from app.services.appointment_service import get_appointments
from app.services.treatment_service import get_treatments
from app.services.invoice_service import get_invoices


@pytest.mark.asyncio
async def test_list_pages_load_related_records_in_batches(mock_db, monkeypatch):
    clinic = ObjectId("60d5ec49f1b2c82e88a67890")
    dentist = ObjectId("60d5ec49f1b2c82e88a22222")
    user = {"id": "60d5ec49f1b2c82e88a11111", "clinicId": str(clinic), "role": "administrator"}
    now = datetime.now(timezone.utc)
    for index in range(3):
        patient = ObjectId()
        await mock_db.patients.insert_one({"_id": patient, "clinicId": clinic, "name": f"Patient {index}"})
        await mock_db.appointments.insert_one({"clinicId": clinic, "patientId": patient, "dentistId": dentist, "date": now})
        await mock_db.treatments.insert_one({"clinicId": clinic, "patientId": patient, "dentistId": dentist, "createdAt": now})
        await mock_db.invoices.insert_one({"clinicId": clinic, "patientId": patient, "createdAt": now})

    patient_find = Mock(wraps=mock_db.patients.find)
    user_find = Mock(wraps=mock_db.users.find)
    monkeypatch.setattr(mock_db.patients, "find", patient_find)
    monkeypatch.setattr(mock_db.users, "find", user_find)
    for fetch, expected_user_lookups in ((get_appointments, 1), (get_treatments, 1), (get_invoices, 0)):
        patient_find.reset_mock()
        user_find.reset_mock()
        response = await fetch(mock_db, user, limit=10)
        assert len(response["data"]) == 3
        assert all(row["patient"]["name"].startswith("Patient ") for row in response["data"])
        assert patient_find.call_count == 1
        assert user_find.call_count == expected_user_lookups


@pytest.mark.asyncio
async def test_reconnect_skips_completed_initialization(monkeypatch):
    from app.database import connection

    database = object()
    client = Mock()
    client.__getitem__ = Mock(return_value=database)
    client.admin.command = AsyncMock(return_value={"ok": 1})
    monkeypatch.setattr(connection, "client", client)
    monkeypatch.setattr(connection, "_database_initialized", True)
    monkeypatch.setattr(connection, "database_ready", False)
    monkeypatch.setattr(connection, "db", None)
    initialize = AsyncMock()
    monkeypatch.setattr(connection, "ensure_indexes", initialize)
    await connection._connect_to_mongo_locked()
    assert connection.database_ready
    initialize.assert_not_awaited()


@pytest.mark.asyncio
async def test_dashboard_counts_return_together(mock_db):
    from app.api.routes.dashboard import get_dashboard_stats

    user = {"id": "60d5ec49f1b2c82e88a11111", "clinicId": "60d5ec49f1b2c82e88a67890", "role": "administrator"}
    result = await get_dashboard_stats(user, mock_db)
    assert result["success"]
    assert result["data"]["totalDentists"] >= 1
    assert result["data"]["monthlyRevenue"] == 0
