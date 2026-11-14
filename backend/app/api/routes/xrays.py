import os
import uuid
from datetime import datetime, timezone
from typing import Optional, Dict, Any
from bson import ObjectId
import filetype
from fastapi import APIRouter, Depends, Request, status, HTTPException, UploadFile, File, Form, Query
from fastapi.responses import FileResponse
from pymongo.asynchronous.database import AsyncDatabase
from app.database.connection import get_database
from app.api.deps import get_current_user, require_roles
from app.core.config import settings
from app.schemas.base import serialize_doc
from app.services.audit_service import log_audit_event
from app.services.record_access import clinic_scope, get_linked_patient, is_same_record_id

router = APIRouter(prefix="/xrays", tags=["X-Ray Vault"])

ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp", "image/dicom", "application/dicom"}
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".dcm"}
MAX_XRAY_UPLOAD_SIZE = 10 * 1024 * 1024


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


@router.get("", status_code=status.HTTP_200_OK)
@router.get("/", status_code=status.HTTP_200_OK, include_in_schema=False)
async def list_xrays(
    patient: Optional[str] = Query(None),
    type: Optional[str] = Query(None),
    current_user: dict = Depends(require_roles("administrator", "dentist")),
    db: AsyncDatabase = Depends(get_database)
):
    filters: list[Dict[str, Any]] = [clinic_scope(current_user)]
    if patient and ObjectId.is_valid(patient):
        filters.append({"$or": [{"patient": ObjectId(patient)}, {"patientId": ObjectId(patient)}]})
    if type:
        filters.append({"type": type})
    query = filters[0] if len(filters) == 1 else {"$and": filters}

    raw_xrays = await db.xrays.find(query).sort("createdAt", -1).to_list(length=100)
    results = []
    for x in raw_xrays:
        serialized = serialize_doc(x)
        serialized["url"] = f"/api/xrays/{x['_id']}/file"
        
        # Populate patient name
        pat_id = x.get("patient") or x.get("patientId")
        if pat_id and isinstance(pat_id, ObjectId):
            pat = await db.patients.find_one(clinic_scope(current_user, {"_id": pat_id}), {"firstName": 1, "lastName": 1, "name": 1})
            if pat:
                serialized["patient"] = serialize_doc(pat)
        results.append(serialized)

    return {"success": True, "count": len(results), "data": results}


@router.post("/upload", status_code=status.HTTP_201_CREATED)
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
    pat_obj = await db.patients.find_one(clinic_scope(current_user, {"_id": ObjectId(target_patient_id)}))
    if not pat_obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")

    ext = os.path.splitext(file.filename)[1].lower() if file.filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file type. Allowed: JPG, PNG, WEBP, DICOM"
        )

    # Read and validate size and magic bytes
    content = await file.read(MAX_XRAY_UPLOAD_SIZE + 1)
    if len(content) > MAX_XRAY_UPLOAD_SIZE:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File size exceeds maximum 10 MB limit")

    detected_mime = verified_mime_type(content[:256])
    if not detected_mime:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File content does not match genuine image header")
    extension_mime = {
        ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png",
        ".webp": "image/webp", ".dcm": "application/dicom",
    }[ext]
    if detected_mime != extension_mime:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File extension does not match its content")

    # Save into secure vault outside public static directory
    os.makedirs(settings.STORAGE_VAULT_DIR, exist_ok=True)
    stored_filename = f"xray_{uuid.uuid4().hex}{ext or '.jpg'}"
    stored_path = os.path.join(settings.STORAGE_VAULT_DIR, stored_filename)

    with open(stored_path, "wb") as f:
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
        "originalFilename": file.filename,
        "storedFilename": stored_filename,
        "filePath": stored_path,
        "imageUrl": f"/api/xrays/{stored_filename}",
        "fileSize": len(content),
        "mimeType": detected_mime,
        "createdAt": now,
        "updatedAt": now
    }

    result = await db.xrays.insert_one(xray_doc)
    xray_doc["_id"] = result.inserted_id

    ip_address = request.client.host if request.client else None
    await log_audit_event(
        db=db,
        action="UPLOAD_XRAY",
        entity="XRay",
        entity_id=str(result.inserted_id),
        user=current_user,
        details={"patientId": target_patient_id, "filename": file.filename},
        ip_address=ip_address
    )

    serialized = serialize_doc(xray_doc)
    serialized["url"] = f"/api/xrays/{result.inserted_id}/file"
    return {"success": True, "data": serialized}


@router.get("/{xray_id}", status_code=status.HTTP_200_OK)
async def get_xray(
    xray_id: str,
    current_user: dict = Depends(require_roles("administrator", "dentist")),
    db: AsyncDatabase = Depends(get_database)
):
    if not ObjectId.is_valid(xray_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="X-Ray record not found")

    xray = await db.xrays.find_one(clinic_scope(current_user, {"_id": ObjectId(xray_id)}))
    if not xray:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="X-Ray record not found")

    serialized = serialize_doc(xray)
    serialized["url"] = f"/api/xrays/{xray['_id']}/file"
    return {"success": True, "data": serialized}


@router.get("/patient/{patient_id}", status_code=status.HTTP_200_OK)
async def get_patient_xrays(
    patient_id: str,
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
    elif current_user.get("role") not in {"administrator", "dentist"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to view X-Ray records")
    raw_xrays = await db.xrays.find(clinic_scope(current_user, {"$or": [{"patient": p_id}, {"patientId": p_id}]})).sort("createdAt", -1).to_list(length=100)
    results = []
    for x in raw_xrays:
        serialized = serialize_doc(x)
        serialized["url"] = f"/api/xrays/{x['_id']}/file"
        results.append(serialized)

    return {"success": True, "count": len(results), "data": results}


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
    if not xray or not os.path.exists(xray.get("filePath", "")):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="X-Ray file not found")

    if current_user.get("role") == "patient":
        linked_patient = await get_linked_patient(db, current_user)
        xray_patient_id = xray.get("patient") or xray.get("patientId")
        if not linked_patient or not is_same_record_id(xray_patient_id, linked_patient.get("_id")):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="X-Ray file not found")
    elif current_user.get("role") not in {"administrator", "dentist"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to view X-Ray files")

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

    return FileResponse(
        path=xray["filePath"],
        media_type=xray.get("mimeType", "image/jpeg"),
        filename=xray.get("originalFilename", "xray.jpg")
    )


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

    if os.path.exists(xray.get("filePath", "")):
        try:
            os.remove(xray["filePath"])
        except Exception:
            pass

    await db.xrays.delete_one(clinic_scope(current_user, {"_id": ObjectId(xray_id)}))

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
