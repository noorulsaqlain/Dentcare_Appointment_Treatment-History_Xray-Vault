import sys
import copy
import re
import secrets
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime, timezone, timedelta
from bson import ObjectId
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
import jwt

backend_path = Path(__file__).resolve().parent.parent
if str(backend_path) not in sys.path:
    sys.path.insert(0, str(backend_path))

from app.main import app
from app.database.connection import get_database, get_database_if_available
from app.core.config import settings
import app.core.clerk as clerk_module
import app.services.auth_service as auth_service_module
import app.api.routes.admin as admin_route_module

# Generate ephemeral test RSA key pair for RS256 testing
_test_private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
_test_public_key = _test_private_key.public_key()

TEST_PRIVATE_PEM = _test_private_key.private_bytes(
    encoding=serialization.Encoding.PEM,
    format=serialization.PrivateFormat.PKCS8,
    encryption_algorithm=serialization.NoEncryption()
)
TEST_PUBLIC_PEM = _test_public_key.public_bytes(
    encoding=serialization.Encoding.PEM,
    format=serialization.PublicFormat.SubjectPublicKeyInfo
)


class MockSigningKey:
    def __init__(self, key):
        self.key = key


class MockJWKClient:
    def __init__(self, pub_key):
        self.pub_key = pub_key

    def get_signing_key_from_jwt(self, token: str):
        return MockSigningKey(self.pub_key)


def create_test_clerk_token(
    sub: str = "user_clerk_test_123",
    email: str = "dentist@test.com",
    name: str = "Dr. Test Dentist",
    role: str = "dentist",
    clinic_id: str = "60d5ec49f1b2c82e88a67890",
    email_verified: bool = True,
    iss: str = None,
    azp: str = "http://localhost:5173",
    expires_delta: timedelta = timedelta(hours=1),
    expired: bool = False,
    private_key_pem: bytes = TEST_PRIVATE_PEM
) -> str:
    """Generates signed RS256 Clerk JWT for testing."""
    now = datetime.now(timezone.utc)
    if expired:
        exp = now - timedelta(hours=1)
        nbf = now - timedelta(hours=2)
    else:
        exp = now + expires_delta
        nbf = now - timedelta(minutes=1)

    payload = {
        "sub": sub,
        "iss": iss or settings.CLERK_ISSUER,
        "iat": int(now.timestamp()),
        "nbf": int(nbf.timestamp()),
        "exp": int(exp.timestamp()),
        "azp": azp,
        "email": email,
        "email_verified": email_verified,
        "name": name,
        "role": role,
        "clinicId": clinic_id
    }
    return jwt.encode(payload, private_key_pem, algorithm="RS256")


def create_staff_test_headers(user_id: str, role: str) -> dict[str, str]:
    from app.core.staff_auth import STAFF_COOKIE_NAME

    now = datetime.now(timezone.utc)
    token = jwt.encode({
        "sub": user_id,
        "role": role,
        "typ": "staff",
        "iat": now,
        "exp": now + timedelta(hours=1),
    }, settings.STAFF_JWT_SECRET, algorithm="HS256")
    return {
        "Cookie": f"{STAFF_COOKIE_NAME}={token}",
        "Origin": "http://localhost:5173",
        "X-DentCare-Request": "1",
    }


class MockCursor:
    def __init__(self, docs):
        self._docs = docs

    def sort(self, key, direction=1):
        return self

    def skip(self, n):
        self._docs = self._docs[n:]
        return self

    def limit(self, n):
        if n and n > 0:
            self._docs = self._docs[:n]
        return self

    async def to_list(self, length=None):
        if length is not None:
            return self._docs[:length]
        return self._docs

    def __aiter__(self):
        self._iterator = iter(self._docs)
        return self

    async def __anext__(self):
        try:
            return next(self._iterator)
        except StopIteration:
            raise StopAsyncIteration


class MockCollection:
    def __init__(self):
        self.docs = []
        self.indexes = []

    async def list_indexes(self):
        return MockCursor(copy.deepcopy(self.indexes))

    async def drop_index(self, name):
        self.indexes = [index for index in self.indexes if index.get("name") != name]

    async def create_index(self, keys, **options):
        key_pairs = list(keys.items()) if isinstance(keys, dict) else list(keys)
        name = options.pop("name", None) or "_".join(f"{key}_{direction}" for key, direction in key_pairs)
        index = {"name": name, "key": dict(key_pairs), **copy.deepcopy(options)}
        existing = next((item for item in self.indexes if item.get("name") == name), None)
        if existing:
            self.indexes[self.indexes.index(existing)] = index
        else:
            self.indexes.append(index)
        return name

    def _matches(self, doc, query):
        if not query:
            return True
        for k, v in query.items():
            if k == "$or" and isinstance(v, list):
                if not any(self._matches(doc, cond) for cond in v):
                    return False
            elif k == "$and" and isinstance(v, list):
                if not all(self._matches(doc, cond) for cond in v):
                    return False
            elif k == "$ne":
                continue
            elif isinstance(v, dict) and any(str(op).startswith("$") for op in v):
                actual = doc.get(k)
                for op, expected in v.items():
                    if op == "$ne" and actual == expected:
                        return False
                    if op == "$in" and not (any(item in expected for item in actual) if isinstance(actual, list) else actual in expected):
                        return False
                    if op == "$nin" and actual in expected:
                        return False
                    if op == "$exists" and ((k in doc) != bool(expected)):
                        return False
                    if op == "$gt" and (actual is None or not actual > expected):
                        return False
                    if op == "$gte" and (actual is None or not actual >= expected):
                        return False
                    if op == "$lt" and (actual is None or not actual < expected):
                        return False
                    if op == "$lte" and (actual is None or not actual <= expected):
                        return False
                    if op == "$regex":
                        flags = re.IGNORECASE if v.get("$options") == "i" else 0
                        if actual is None or re.search(expected, str(actual), flags) is None:
                            return False
                    if op == "$options":
                        continue
            elif doc.get(k) != v:
                return False
        return True

    @staticmethod
    def _project(doc, projection):
        if not projection:
            return doc
        included = {key for key, enabled in projection.items() if enabled and key != "_id"}
        if included:
            result = {key: doc[key] for key in included if key in doc}
            if projection.get("_id", 1) and "_id" in doc:
                result["_id"] = doc["_id"]
            return result
        return {key: value for key, value in doc.items() if projection.get(key, 1) != 0}

    async def find_one(self, query=None, projection=None, sort=None):
        if query is None:
            query = {}
        matching = [d for d in self.docs if self._matches(d, query)]
        if sort and matching:
            key, direction = sort[0]
            matching.sort(key=lambda item: item.get(key) or "", reverse=direction < 0)
        for d in matching:
            res = copy.deepcopy(d)
            return self._project(res, projection)
        return None

    def find(self, query=None, projection=None):
        matching = [self._project(copy.deepcopy(d), projection) for d in self.docs if self._matches(d, query or {})]
        return MockCursor(matching)

    async def insert_one(self, doc):
        d = copy.deepcopy(doc)
        if "_id" not in d:
            d["_id"] = ObjectId()
        self.docs.append(d)
        res = MagicMock()
        res.inserted_id = d["_id"]
        return res

    async def find_one_and_update(self, query, update, return_document=True, projection=None, upsert=False):
        for idx, d in enumerate(self.docs):
            if self._matches(d, query):
                if "$set" in update:
                    for sk, sv in update["$set"].items():
                        d[sk] = sv
                if "$inc" in update:
                    for sk, sv in update["$inc"].items():
                        d[sk] = d.get(sk, 0) + sv
                if "$unset" in update:
                    for sk in update["$unset"]:
                        d.pop(sk, None)
                if "$addToSet" in update:
                    for sk, sv in update["$addToSet"].items():
                        values = d.setdefault(sk, [])
                        if sv not in values:
                            values.append(copy.deepcopy(sv))
                if "$pull" in update:
                    for sk, sv in update["$pull"].items():
                        d[sk] = [value for value in d.get(sk, []) if value != sv]
                if "$push" in update:
                    for sk, sv in update["$push"].items():
                        d.setdefault(sk, []).append(copy.deepcopy(sv))
                res = copy.deepcopy(d)
                if projection and "password" in projection and projection["password"] == 0:
                    res.pop("password", None)
                return res
        if upsert:
            d = {k: copy.deepcopy(v) for k, v in query.items() if not k.startswith("$") and not isinstance(v, dict)}
            for sk, sv in update.get("$setOnInsert", {}).items():
                d[sk] = copy.deepcopy(sv)
            for sk, sv in update.get("$set", {}).items():
                d[sk] = copy.deepcopy(sv)
            for sk, sv in update.get("$inc", {}).items():
                d[sk] = d.get(sk, 0) + sv
            d.setdefault("_id", ObjectId())
            self.docs.append(d)
            res = copy.deepcopy(d)
            if projection and projection.get("password") == 0:
                res.pop("password", None)
            return res
        return None

    async def update_one(self, query, update, upsert=False):
        for d in self.docs:
            if self._matches(d, query):
                if "$set" in update:
                    for sk, sv in update["$set"].items():
                        d[sk] = sv
                if "$inc" in update:
                    for sk, sv in update["$inc"].items():
                        d[sk] = d.get(sk, 0) + sv
                if "$unset" in update:
                    for sk in update["$unset"]:
                        d.pop(sk, None)
                if "$addToSet" in update:
                    for key, value in update["$addToSet"].items():
                        values = d.setdefault(key, [])
                        if value not in values:
                            values.append(copy.deepcopy(value))
                if "$pull" in update:
                    for key, value in update["$pull"].items():
                        d[key] = [item for item in d.get(key, []) if item != value]
                res = MagicMock()
                res.modified_count = 1
                return res
        if upsert:
            document = {k: copy.deepcopy(v) for k, v in query.items() if not k.startswith("$") and not isinstance(v, dict)}
            for key, value in update.get("$setOnInsert", {}).items():
                document[key] = copy.deepcopy(value)
            for key, value in update.get("$set", {}).items():
                document[key] = copy.deepcopy(value)
            document.setdefault("_id", ObjectId())
            self.docs.append(document)
            res = MagicMock()
            res.modified_count = 0
            res.upserted_id = document["_id"]
            return res
        res = MagicMock()
        res.modified_count = 0
        return res

    async def delete_one(self, query):
        initial = len(self.docs)
        self.docs = [d for d in self.docs if not self._matches(d, query)]
        res = MagicMock()
        res.deleted_count = initial - len(self.docs)
        return res

    async def count_documents(self, query=None):
        if not query:
            return len(self.docs)
        return sum(1 for d in self.docs if self._matches(d, query))

    async def aggregate(self, pipeline):
        counts = {}
        for d in self.docs:
            role = d.get("role", "patient")
            counts[role] = counts.get(role, 0) + 1
        return MockCursor([{"_id": r, "count": c} for r, c in counts.items()])


class MockDatabase:
    def __init__(self):
        self.users = MockCollection()
        self.users_staff = MockCollection()
        self.patients = MockCollection()
        self.appointments = MockCollection()
        self.treatments = MockCollection()
        self.audit_logs = MockCollection()
        self.clinics = MockCollection()
        self.clerk_webhook_events = MockCollection()
        self.xrays = MockCollection()
        self.xray_files = MockCollection()
        self.invoices = MockCollection()
        self.sequences = MockCollection()
        self.services = MockCollection()
        self.notifications = MockCollection()

    async def command(self, name):
        assert name == "ping"
        return {"ok": 1}


@pytest.fixture(autouse=True)
def mock_clerk_jwks(monkeypatch):
    """Automatically redirects Clerk JWKS client to use test RSA key."""
    mock_client = MockJWKClient(TEST_PUBLIC_PEM)
    monkeypatch.setattr(clerk_module, "get_jwk_client", lambda: mock_client)
    monkeypatch.setattr(clerk_module, "fetch_clerk_user_profile", AsyncMock(return_value={
        "clerkId": "user_mock_clerk",
        "email": "auto_fetched@test.com",
        "name": "Auto Fetched User",
        "firstName": "Auto",
        "lastName": "Fetched User",
        "emailVerified": True,
        "avatar": "default-avatar.png"
    }))
    monkeypatch.setattr(auth_service_module, "update_clerk_public_metadata", AsyncMock())
    monkeypatch.setattr(admin_route_module, "update_clerk_public_metadata", AsyncMock())


@pytest.fixture(autouse=True)
def isolated_staff_signing_secret(monkeypatch):
    from app.core.staff_auth import reset_login_attempts

    monkeypatch.setattr(settings, "STAFF_JWT_SECRET", secrets.token_urlsafe(48))
    reset_login_attempts()
    yield
    reset_login_attempts()


@pytest_asyncio.fixture
async def mock_db():
    db = MockDatabase()
    now = datetime.now(timezone.utc)

    # Seed default clinic users for tests
    clinic_id = ObjectId("60d5ec49f1b2c82e88a67890")

    # 1. Administrator
    admin_id = ObjectId("60d5ec49f1b2c82e88a11111")
    await db.users.insert_one({
        "_id": admin_id,
        "clerkId": "user_admin_123",
        "name": "Dr. Sarah Admin",
        "email": "admin@dentcare.com",
        "role": "administrator",
        "clinicId": clinic_id,
        "isActive": True,
        "status": "active",
        "createdAt": now,
        "updatedAt": now
    })

    # 2. Dentist
    dentist_id = ObjectId("60d5ec49f1b2c82e88a22222")
    await db.users.insert_one({
        "_id": dentist_id,
        "clerkId": "user_dentist_123",
        "name": "Dr. John Dentist",
        "email": "dentist@dentcare.com",
        "role": "dentist",
        "clinicId": clinic_id,
        "isActive": True,
        "status": "active",
        "createdAt": now,
        "updatedAt": now
    })

    for role, user_id, email in [
        ("administrator", admin_id, "admin@dentcare.com"),
        ("dentist", dentist_id, "dentist@dentcare.com"),
    ]:
        await db.users_staff.insert_one({"_id": user_id, "email": email, "role": role, "isActive": True})

    # 4. Patient
    patient_id = ObjectId("60d5ec49f1b2c82e88a44444")
    await db.users.insert_one({
        "_id": patient_id,
        "clerkId": "user_patient_123",
        "name": "Peter Patient",
        "email": "patient@dentcare.com",
        "role": "patient",
        "clinicId": clinic_id,
        "isActive": True,
        "status": "active",
        "createdAt": now,
        "updatedAt": now
    })

    # 5. Suspended User
    suspended_id = ObjectId("60d5ec49f1b2c82e88a55555")
    await db.users.insert_one({
        "_id": suspended_id,
        "clerkId": "user_suspended_123",
        "name": "Suspended User",
        "email": "suspended@dentcare.com",
        "role": "patient",
        "clinicId": clinic_id,
        "isActive": False,
        "status": "suspended",
        "createdAt": now,
        "updatedAt": now
    })

    # 6. Legacy user without clerkId (for email linking test)
    legacy_id = ObjectId("60d5ec49f1b2c82e88a66666")
    await db.users.insert_one({
        "_id": legacy_id,
        "name": "Legacy User",
        "email": "legacy@dentcare.com",
        "role": "dentist",
        "clinicId": clinic_id,
        "isActive": True,
        "status": "active",
        "createdAt": now,
        "updatedAt": now
    })

    return db


@pytest_asyncio.fixture
async def async_client(mock_db):
    app.dependency_overrides[get_database] = lambda: mock_db
    app.dependency_overrides[get_database_if_available] = lambda: mock_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()
