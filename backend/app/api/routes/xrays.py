import base64
import hashlib
import hmac
import json
import os
import re
import uuid
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Optional, Dict, Any
from bson import ObjectId
import filetype
from fastapi import APIRouter, Depends, Request, status, HTTPException, UploadFile, File, Form, Query
from fastapi.responses import FileResponse, Response
from pydantic import ValidationError
from pymongo.asynchronous.database import AsyncDatabase
from app.database.connection import get_database
from app.api.deps import get_current_user, require_roles
from app.core.config import settings
from app.core.rate_limits import limiter
from app.schemas.base import serialize_doc
from app.schemas.common import SignedFileURLSchema
from app.schemas.xray import XRayUploadMetadataSchema
from app.services.audit_service import log_audit_event
from app.services.record_access import clinic_scope, patient_scope, clinical_patient_scope, get_assigned_patient_ids, get_linked_patient, is_same_record_id
from app.services.reference_lookup import reference_ids, load_reference_map

router = APIRouter(prefix="/xrays", tags=["X-Ray Vault"])

ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp", "image/dicom", "application/dicom"}
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".dcm"}
ALLOWED_XRAY_TYPES = {"periapical", "bitewing", "panoramic", "cephalometric", "cbct", "other"}
MAX_XRAY_UPLOAD_SIZE = min(max(1, settings.MAX_UPLOAD_SIZE_BYTES), 10 * 1024 * 1024)
SIGNED_URL_TTL_SECONDS = 300


def serialize_xray_metadata(xray: Dict[str, Any]) -> Dict[str, Any]:
    """Serialize public metadata without returning internal filesystem paths."""
    metadata = serialize_doc(xray)
    metadata.pop("filePath", None)
    return metadata


def validate_file_magic_bytes(header: bytes) -> bool:
    """Verifies that uploaded file starts with genuine image or DICOM magic bytes using filetype library."""
    if len(header) < 4:
        return False
    # Check using filetype library
    kind = filetype.guess(header)
    if kind is not None and kind.mime in ALLOWED_MIME_TYPES:
        return True
    # DICOM check: usually has 128 byte preamble followed by 'DICM'
    if len(header) >= 132 and header[128:132] == b"DICM":
        return True
    return False


def verified_mime_type(header: bytes) -> Optional[str]:
    kind = filetype.guess(header)
    if kind is not None and kind.mime in ALLOWED_MIME_TYPES:
        return kind.mime
    if len(header) >= 132 and header[128:132] == b"DICM":
        return "application/dicom"
    return None


def _encode_url_payload(payload: Dict[str, Any]) -> str:
    return base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode("utf-8")).decode("ascii").rstrip("=")


def _sign_file_access(payload: Dict[str, Any]) -> str:
    secret = settings.STAFF_JWT_SECRET.encode("utf-8")
    if len(secret) < 32:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Private file access is not configured")
    encoded = _encode_url_payload(payload)
    signature = hmac.new(secret, encoded.encode("ascii"), hashlib.sha256).digest()
    return f"{encoded}.{base64.urlsafe_b64encode(signature).decode('ascii').rstrip('=')}"


def _verify_file_access(token: str) -> Dict[str, Any]:
    try:
        encoded, encoded_signature = token.split(".", 1)
        secret = settings.STAFF_JWT_SECRET.encode("utf-8")
        signature = base64.urlsafe_b64decode(encoded_signature + "=" * (-len(encoded_signature) % 4))
        expected = hmac.new(secret, encoded.encode("ascii"), hashlib.sha256).digest()
        if len(secret) < 32 or not hmac.compare_digest(signature, expected):
            raise ValueError("invalid signature")
        payload_bytes = base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4))
        payload = json.loads(payload_bytes.decode("utf-8"))
        now = int(datetime.now(timezone.utc).timestamp())
        if (
            payload.get("scope") != "xray:read"
            or not isinstance(payload.get("iat"), int)
            or not isinstance(payload.get("exp"), int)
            or payload["iat"] > now
            or payload["exp"] <= now
            or payload["exp"] - payload["iat"] > SIGNED_URL_TTL_SECONDS
            or not ObjectId.is_valid(str(payload.get("xrayId") or ""))
            or not payload.get("clinicId")
            or not payload.get("sub")
        ):
            raise ValueError("invalid claims")
        return payload
    except (ValueError, TypeError, KeyError, json.JSONDecodeError):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Signed file URL is invalid or expired") from None


def _date_filter(start_date: Optional[str], end_date: Optional[str]) -> Dict[str, Any]:
    result: Dict[str, Any] = {}
    try:
        if start_date:
            result["$gte"] = date.fromisoformat(start_date).isoformat()
        if end_date:
            result["$lte"] = date.fromisoformat(end_date).isoformat()
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid X-Ray date filter") from None
    if "$gte" in result and "$lte" in result and result["$gte"] > result["$lte"]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Start date must be before end date")
    return result


def _private_vault_root() -> str:
    vault_path = os.path.realpath(settings.STORAGE_VAULT_DIR)
    project_root = Path(__file__).resolve().parents[4]
    public_roots = [
        os.path.realpath(project_root / "frontend" / "public"),
        os.path.realpath(project_root / "frontend" / "dist"),
        os.path.realpath(project_root / "backend" / "app" / "static"),
    ]
    for public_root in public_roots:
        try:
            if os.path.commonpath([public_root, vault_path]) == public_root:
                raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Private file storage is configured under a public directory")
        except ValueError:
            continue
    return vault_path


def _resolve_vault_file(file_path: str) -> Optional[str]:
    if not file_path:
        return None
    vault_path = _private_vault_root()
    resolved_path = os.path.realpath(file_path)
    try:
        if os.path.commonpath([vault_path, resolved_path]) == vault_path and os.path.isfile(resolved_path):
            return resolved_path
    except ValueError:
        return None
    return None


async def _authorize_xray_access(db: AsyncDatabase, xray: Dict[str, Any], user: Dict[str, Any]) -> None:
    role = user.get("role")
    if role == "patient":
        linked_patient = await get_linked_patient(db, user)
        patient_id = xray.get("patient") or xray.get("patientId")
        if not linked_patient or not is_same_record_id(patient_id, linked_patient.get("_id")):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="X-Ray file not found")
    elif role == "dentist":
        patient_id = xray.get("patient") or xray.get("patientId")
        if not patient_id or not await db.patients.find_one(await clinical_patient_scope(db, user, {"_id": patient_id})):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="X-Ray file not found")
    elif role != "administrator":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to view X-Ray files")


async def _build_xray_file_response(db: AsyncDatabase, xray: Dict[str, Any]):
    safe_filename = re.sub(r"[^A-Za-z0-9._ -]", "_", str(xray.get("originalFilename") or "xray"))[:100] or "xray"
    if xray.get("fileStorage") == "mongodb":
        file_record = await db.xray_files.find_one({"xrayId": xray["_id"], "clinicId": xray.get("clinicId")})
        if not file_record or not isinstance(file_record.get("data"), bytes):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="X-Ray file not found")
        return Response(
            content=file_record["data"],
            media_type=xray.get("mimeType", "application/octet-stream"),
            headers={"Content-Disposition": f'attachment; filename="{safe_filename}"', "Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"},
        )

    resolved_path = _resolve_vault_file(xray.get("filePath", ""))
    if not resolved_path:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="X-Ray file not found")
    return FileResponse(
        path=resolved_path,
        media_type=xray.get("mimeType", "image/jpeg"),
        filename=safe_filename,
        headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"},
    )


@router.get("", status_code=status.HTTP_200_OK)
@router.get("/", status_code=status.HTTP_200_OK, include_in_schema=False)
async def list_xrays(
    patient: Optional[str] = Query(None),
    type: Optional[str] = Query(None),
    startDate: Optional[str] = Query(None),
    endDate: Optional[str] = Query(None),
    search: Optional[str] = Query(None, max_length=100),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(require_roles("administrator", "dentist", "patient")),
    db: AsyncDatabase = Depends(get_database)
):
    filters: list[Dict[str, Any]] = [clinic_scope(current_user)]
    if current_user.get("role") == "patient":
        linked_patient = await get_linked_patient(db, current_user)
        if not linked_patient:
            return {"success": True, "count": 0, "pagination": {"page": page, "limit": limit, "total": 0, "totalPages": 0}, "data": []}
        if patient and not is_same_record_id(patient, linked_patient.get("_id")):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="X-Ray records not found")
        patient_id = linked_patient["_id"]
        filters.append({"$or": [{"patient": patient_id}, {"patientId": patient_id}]})
    elif current_user.get("role") == "dentist":
        assigned_ids = await get_assigned_patient_ids(db, current_user)
        filters.append({"$or": [{"patient": {"$in": assigned_ids}}, {"patientId": {"$in": assigned_ids}}]})
    if patient:
        if not ObjectId.is_valid(patient):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid patient ID")
        filters.append({"$or": [{"patient": ObjectId(patient)}, {"patientId": ObjectId(patient)}]})
    if type:
        if type not in ALLOWED_XRAY_TYPES:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported X-Ray category")
        filters.append({"type": type})
    date_query = _date_filter(startDate, endDate)
    if date_query:
        filters.append({"takenDate": date_query})
    if search and search.strip():
        pattern = re.escape(search.strip())
        matching_patients = await db.patients.find(
            clinic_scope(current_user, {"$or": [
                {field: {"$regex": pattern, "$options": "i"}} for field in ("name", "firstName", "lastName")
            ]}),
            {"_id": 1},
        ).to_list(length=None)
        patient_ids = [patient["_id"] for patient in matching_patients]
        filters.append({"$or": [
            *[{field: {"$regex": pattern, "$options": "i"}} for field in ("type", "teethNumbers", "findings", "notes")],
            {"patient": {"$in": patient_ids}},
            {"patientId": {"$in": patient_ids}},
        ]})
    query = filters[0] if len(filters) == 1 else {"$and": filters}

    total = await db.xrays.count_documents(query)
    raw_xrays = await db.xrays.find(query).sort("createdAt", -1).skip((page - 1) * limit).limit(limit).to_list(length=limit)
    patients = await load_reference_map(
        db.patients, reference_ids(raw_xrays, "patient", "patientId"),
        clinic_scope(current_user), {"firstName": 1, "lastName": 1, "name": 1},
    )
    results = []
    for x in raw_xrays:
        serialized = serialize_xray_metadata(x)
        serialized["url"] = f"/api/xrays/{x['_id']}/file"
        
        # Populate patient name
        pat_id = x.get("patient") or x.get("patientId")
        if pat_id and isinstance(pat_id, ObjectId):
            pat = patients.get(pat_id)
            if pat:
                serialized["patient"] = serialize_doc(pat)
        results.append(serialized)

    return {"success": True, "count": len(results), "pagination": {"page": page, "limit": limit, "total": total, "totalPages": (total + limit - 1) // limit}, "data": results}


@router.post("/upload", status_code=status.HTTP_201_CREATED)
@limiter.limit("10/minute")
async def upload_xray(
    request: Request,
    file: UploadFile = File(...),
    patientId: Optional[str] = Form(None),
    patient: Optional[str] = Form(None),
    type: str = Form("bitewing"),
    takenDate: Optional[str] = Form(None),
    notes: Optional[str] = Form(""),
    findings: Optional[str] = Form(""),
    teethNumbers: Optional[str] = Form(None),
    current_user: dict = Depends(require_roles("administrator", "dentist")),
    db: AsyncDatabase = Depends(get_database)
):
    target_patient_id = patientId or patient
    if not target_patient_id or not ObjectId.is_valid(target_patient_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid patient ID")

    clinic_id = current_user.get("clinicId")
    if not clinic_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Your account is not assigned to a clinic")
    pat_obj = await db.patients.find_one(await clinical_patient_scope(db, current_user, {"_id": ObjectId(target_patient_id)}))
    if not pat_obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")

    try:
        metadata = XRayUploadMetadataSchema(
            patientId=target_patient_id,
            type=type,
            takenDate=takenDate,
            notes=notes or "",
            findings=findings or "",
            teethNumbers=teethNumbers,
        )
    except ValidationError as exc:
        first_error = exc.errors()[0]
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid X-Ray metadata: {first_error.get('msg', 'invalid value')}") from None
    type = metadata.type
    takenDate = metadata.takenDate
    notes = metadata.notes
    findings = metadata.findings
    teethNumbers = metadata.teethNumbers

    original_filename = str(file.filename or "").replace("\\", "/").split("/")[-1]
    ext = os.path.splitext(original_filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file type. Allowed: JPG, PNG, WEBP, DICOM"
        )

    # Read and validate size and magic bytes
    content = await file.read(MAX_XRAY_UPLOAD_SIZE + 1)
    if len(content) > MAX_XRAY_UPLOAD_SIZE:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail=f"File size exceeds the configured X-Ray upload limit of {MAX_XRAY_UPLOAD_SIZE} bytes")

    detected_mime = verified_mime_type(content[:256])
    if not detected_mime:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File content does not match genuine image header")
    extension_mime = {
        ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png",
        ".webp": "image/webp", ".dcm": "application/dicom",
    }[ext]
    if detected_mime != extension_mime:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File extension does not match its content")
    declared_mime = (file.content_type or "").split(";", 1)[0].strip().lower()
    allowed_declared_mimes = ALLOWED_MIME_TYPES | ({"application/octet-stream"} if ext == ".dcm" else set())
    if declared_mime not in allowed_declared_mimes or (declared_mime != "application/octet-stream" and declared_mime != detected_mime):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported or mismatched upload MIME type")

    stored_filename = f"xray_{uuid.uuid4().hex}{ext or '.jpg'}"
    store_in_database = settings.XRAY_STORAGE_BACKEND.strip().lower() == "mongodb"
    stored_path = None
    if not store_in_database:
        vault_root = _private_vault_root()
        os.makedirs(vault_root, mode=0o700, exist_ok=True)
        stored_path = os.path.join(vault_root, stored_filename)
        file_descriptor = os.open(stored_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(file_descriptor, "wb") as f:
            f.write(content)

    now = datetime.now(timezone.utc)
    xray_doc = {
        "patient": ObjectId(target_patient_id),
        "patientId": ObjectId(target_patient_id),
        "uploadedBy": ObjectId(current_user["id"]),
        "clinicId": clinic_id,
        "type": type,
        "notes": notes or "",
        "findings": findings or "",
        "takenDate": takenDate or now.strftime("%Y-%m-%d"),
        "teethNumbers": teethNumbers,
        "originalFilename": re.sub(r"[^A-Za-z0-9._ -]", "_", original_filename)[:120] or stored_filename,
        "storedFilename": stored_filename,
        "filePath": stored_path,
        "fileStorage": "mongodb" if store_in_database else "local",
        "imageUrl": f"/api/xrays/{stored_filename}",
        "fileSize": len(content),
        "mimeType": detected_mime,
        "createdAt": now,
        "updatedAt": now
    }

    try:
        result = await db.xrays.insert_one(xray_doc)
    except Exception:
        if stored_path and os.path.exists(stored_path):
            try:
                os.remove(stored_path)
            except OSError:
                pass
        raise
    xray_doc["_id"] = result.inserted_id
    if store_in_database:
        try:
            await db.xray_files.insert_one({
                "xrayId": result.inserted_id,
                "clinicId": clinic_id,
                "data": content,
                "createdAt": now,
            })
        except Exception:
            await db.xrays.delete_one({"_id": result.inserted_id, "clinicId": clinic_id})
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="X-Ray storage is temporarily unavailable") from None

    ip_address = request.client.host if request.client else None
    await log_audit_event(
        db=db,
        action="UPLOAD_XRAY",
        entity="XRay",
        entity_id=str(result.inserted_id),
        user=current_user,
        details={"patientId": target_patient_id, "filename": xray_doc["originalFilename"]},
        ip_address=ip_address
    )

    serialized = serialize_xray_metadata(xray_doc)
    serialized["url"] = f"/api/xrays/{result.inserted_id}/file"
    return {"success": True, "data": serialized}


@router.get("/{xray_id}", status_code=status.HTTP_200_OK)
async def get_xray(
    xray_id: str,
    current_user: dict = Depends(require_roles("administrator", "dentist", "patient")),
    db: AsyncDatabase = Depends(get_database)
):
    if not ObjectId.is_valid(xray_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="X-Ray record not found")

    xray = await db.xrays.find_one(clinic_scope(current_user, {"_id": ObjectId(xray_id)}))
    if not xray:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="X-Ray record not found")

    await _authorize_xray_access(db, xray, current_user)

    serialized = serialize_xray_metadata(xray)
    serialized["url"] = f"/api/xrays/{xray['_id']}/file"
    return {"success": True, "data": serialized}


@router.get("/patient/{patient_id}", status_code=status.HTTP_200_OK)
async def get_patient_xrays(
    patient_id: str,
    startDate: Optional[str] = Query(None),
    endDate: Optional[str] = Query(None),
    type: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database)
):
    if not ObjectId.is_valid(patient_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid patient ID")

    p_id = ObjectId(patient_id)
    if current_user.get("role") == "patient":
        linked_patient = await get_linked_patient(db, current_user)
        if not linked_patient or not is_same_record_id(p_id, linked_patient.get("_id")):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="X-Ray records not found")
    elif current_user.get("role") == "dentist":
        if not await db.patients.find_one(await clinical_patient_scope(db, current_user, {"_id": p_id})):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="X-Ray records not found")
    elif current_user.get("role") != "administrator":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to view X-Ray records")
    filters: list[Dict[str, Any]] = [{"$or": [{"patient": p_id}, {"patientId": p_id}]}]
    date_query = _date_filter(startDate, endDate)
    if date_query:
        filters.append({"takenDate": date_query})
    if type:
        if type not in ALLOWED_XRAY_TYPES:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported X-Ray category")
        filters.append({"type": type})
    query = clinic_scope(current_user, filters[0] if len(filters) == 1 else {"$and": filters})
    total = await db.xrays.count_documents(query)
    raw_xrays = await db.xrays.find(query).sort("createdAt", -1).skip((page - 1) * limit).limit(limit).to_list(length=limit)
    results = []
    for x in raw_xrays:
        serialized = serialize_xray_metadata(x)
        serialized["url"] = f"/api/xrays/{x['_id']}/file"
        results.append(serialized)

    return {"success": True, "count": len(results), "pagination": {"page": page, "limit": limit, "total": total, "totalPages": (total + limit - 1) // limit}, "data": results}


@router.get("/{xray_id}/file")
async def stream_xray_file(
    xray_id: str,
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database)
):
    """Authenticated endpoint to securely stream X-ray images with audit logging."""
    if not ObjectId.is_valid(xray_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="X-Ray record not found")

    xray = await db.xrays.find_one(clinic_scope(current_user, {"_id": ObjectId(xray_id)}))
    if not xray:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="X-Ray file not found")

    await _authorize_xray_access(db, xray, current_user)
    file_response = await _build_xray_file_response(db, xray)

    ip_address = request.client.host if request.client else None
    await log_audit_event(
        db=db,
        action="VIEW_XRAY",
        entity="XRay",
        entity_id=xray_id,
        user=current_user,
        details={"action": "STREAM_FILE"},
        ip_address=ip_address
    )

    return file_response


@router.post("/{xray_id}/access-url", response_model=SignedFileURLSchema)
async def create_signed_xray_url(
    xray_id: str,
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database),
):
    if not ObjectId.is_valid(xray_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="X-Ray record not found")
    xray = await db.xrays.find_one(clinic_scope(current_user, {"_id": ObjectId(xray_id)}))
    if not xray:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="X-Ray record not found")
    await _authorize_xray_access(db, xray, current_user)

    now = int(datetime.now(timezone.utc).timestamp())
    token = _sign_file_access({
        "scope": "xray:read",
        "xrayId": str(xray["_id"]),
        "clinicId": str(xray.get("clinicId")),
        "sub": str(current_user.get("id") or ""),
        "clerkId": str(current_user.get("clerkId") or ""),
        "role": str(current_user.get("role") or ""),
        "iat": now,
        "exp": now + SIGNED_URL_TTL_SECONDS,
    })
    url_prefix = settings.API_V1_PREFIX.rstrip("/")
    access_url = f"{url_prefix}/xrays/signed/{xray_id}?token={token}"
    ip_address = request.client.host if request.client else None
    await log_audit_event(
        db=db,
        action="ISSUE_XRAY_ACCESS_URL",
        entity="XRay",
        entity_id=xray_id,
        user=current_user,
        details={"expiresIn": SIGNED_URL_TTL_SECONDS},
        ip_address=ip_address,
    )
    return {
        "url": access_url,
        "expiresAt": datetime.fromtimestamp(now + SIGNED_URL_TTL_SECONDS, timezone.utc).isoformat(),
        "expiresIn": SIGNED_URL_TTL_SECONDS,
    }


@router.get("/signed/{xray_id}")
async def stream_xray_file_with_signed_url(
    xray_id: str,
    request: Request,
    token: str = Query(..., min_length=20, max_length=2048),
    db: AsyncDatabase = Depends(get_database),
):
    payload = _verify_file_access(token)
    if payload.get("xrayId") != xray_id or not ObjectId.is_valid(xray_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Signed file URL is invalid or expired")
    user = {"id": payload["sub"], "clerkId": payload.get("clerkId") or "", "role": payload["role"], "clinicId": payload["clinicId"]}
    xray = await db.xrays.find_one(clinic_scope(user, {"_id": ObjectId(xray_id)}))
    if not xray:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="X-Ray file not found")
    await _authorize_xray_access(db, xray, user)
    file_response = await _build_xray_file_response(db, xray)
    ip_address = request.client.host if request.client else None
    await log_audit_event(
        db=db,
        action="VIEW_XRAY",
        entity="XRay",
        entity_id=xray_id,
        user=user,
        details={"action": "SIGNED_URL_STREAM"},
        ip_address=ip_address,
    )
    return file_response


@router.delete("/{xray_id}", status_code=status.HTTP_200_OK)
async def delete_xray(
    xray_id: str,
    request: Request,
    current_user: dict = Depends(require_roles("administrator", "dentist")),
    db: AsyncDatabase = Depends(get_database)
):
    if not ObjectId.is_valid(xray_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="X-Ray record not found")

    xray = await db.xrays.find_one(clinic_scope(current_user, {"_id": ObjectId(xray_id)}))
    if not xray:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="X-Ray record not found")

    if current_user.get("role") == "dentist":
        patient_ref = xray.get("patient") or xray.get("patientId")
        if not patient_ref or not await db.patients.find_one(await clinical_patient_scope(db, current_user, {"_id": patient_ref})):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="X-Ray record not found")

    private_file = _resolve_vault_file(xray.get("filePath", ""))
    if private_file:
        try:
            os.remove(private_file)
        except OSError:
            pass

    await db.xrays.delete_one(clinic_scope(current_user, {"_id": ObjectId(xray_id)}))
    await db.xray_files.delete_one({"xrayId": xray["_id"], "clinicId": xray.get("clinicId")})

    ip_address = request.client.host if request.client else None
    await log_audit_event(
        db=db,
        action="DELETE_XRAY",
        entity="XRay",
        entity_id=xray_id,
        user=current_user,
        details={"originalFilename": xray.get("originalFilename")},
        ip_address=ip_address
    )

    return {"success": True, "data": {}}
