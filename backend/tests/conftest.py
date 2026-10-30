import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock
from bson import ObjectId
import pytest_asyncio
from httpx import AsyncClient, ASGITransport

backend_path = Path(__file__).resolve().parent.parent
if str(backend_path) not in sys.path:
    sys.path.insert(0, str(backend_path))

from app.main import app
from app.database.connection import get_database


class MockCollection:
    def __init__(self):
        self.docs = []

    async def find_one(self, query=None, projection=None):
        if query and "_id" in query and isinstance(query["_id"], ObjectId):
            for d in self.docs:
                if d.get("_id") == query["_id"]:
                    return d
            # Return dummy active dentist/admin for test ID
            return {
                "_id": query["_id"],
                "name": "Dr. Test Dentist",
                "email": "dentist@test.com",
                "role": "dentist",
                "isActive": True,
                "clinicId": ObjectId("60d5ec49f1b2c82e88a67890")
            }
        return None

    async def insert_one(self, doc):
        doc["_id"] = ObjectId()
        self.docs.append(doc)
        res = MagicMock()
        res.inserted_id = doc["_id"]
        return res

    async def count_documents(self, query=None):
        return len(self.docs)


class MockDatabase:
    def __init__(self):
        self.users = MockCollection()
        self.patients = MockCollection()
        self.appointments = MockCollection()
        self.treatments = MockCollection()
        self.audit_logs = MockCollection()
        self.xrays = MockCollection()


@pytest_asyncio.fixture
async def async_client():
    mock_db = MockDatabase()
    app.dependency_overrides[get_database] = lambda: mock_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()
