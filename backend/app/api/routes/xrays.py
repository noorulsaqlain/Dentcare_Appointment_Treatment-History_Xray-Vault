import os
import uuid
from datetime import datetime, timezone
from typing import Optional, Dict, Any
from bson import ObjectId
from fastapi import APIRouter, Depends, Request, status, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse
from pymongo.asynchronous.database import AsyncDatabase
from app.database.connection import get_database
from app.api.deps import get_current_user, require_roles
from app.core.config import settings
from app.schemas.base import serialize_doc
from app.services.audit_service import log_audit_event

router = APIRouter(prefix="/xrays", tags=["X-Ray Vault"])

ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp", "image/dicom", "application/dicom"}
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".dcm"}


def validate_file_magic_bytes(header: bytes) -> bool:
    """Verifies that uploaded file starts with genuine image or DICOM magic bytes."""
    if len(header) < 4:
        return False
    # JPEG: FF D8 FF
    if header.startswith(b"\xff\xd8\xff"):
        return True
    # PNG: 89 50 4E 47
    if header.startswith(b"\x89PNG"):
        return True
    # WEBP: RIFF....WEBP
    if header.startswith(b"RIFF") and b"WEBP" in header[:16]:
        return True
    # DICOM: usually has 128 byte preamble followed by 'DICM'
    if len(header) >= 132 and header[128:132] == b"DICM":
        return True
    return False


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_xray(
    request: Request,
    file: UploadFile = File(...),
    patientId: str = Form(...),
    type: str = Form("bitewing"),
    notes: Optional[str] = Form(""),
    toothNumber: Optional[int] = Form(None),
    current_user: dict = Depends(require_roles("admin", "dentist", "assistant")),
    db: AsyncDatabase = Depends(get_database)
):
    if not ObjectId.is_valid(patientId):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid patient ID")

    patient = await db.patients.find_one({"_id": ObjectId(patientId)})
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")

    ext = os.path.splitext(file.filename)[1].lower() if file.filename else ""
    if ext not in ALLOWED_EXTENSIONS or file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type. Allowed: JPG, PNG, WEBP, DICOM"
        )

    # Read and validate size and magic bytes
    content = await file.read()
    if len(content) > settings.MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File size exceeds maximum 15MB limit")

    if not validate_file_magic_bytes(content[:256]):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File content does not match genuine image header")

    # Save into secure vault outside public static directory
    os.makedirs(settings.STORAGE_VAULT_DIR, exist_ok=True)
    stored_filename = f"xray_{uuid.uuid4().hex}{ext}"
    stored_path = os.path.join(settings.STORAGE_VAULT_DIR, stored_filename)

    with open(stored_path, "wb") as f:
        f.write(content)

    now = datetime.now(timezone.utc)
    clinic_id = current_user.get("clinicId")
    clinic_obj_id = ObjectId(clinic_id) if clinic_id and ObjectId.is_valid(clinic_id) else None

    xray_doc = {
        "patientId": ObjectId(patientId),
        "dentistId": ObjectId(current_user["id"]),
        "clinicId": clinic_obj_id,
        "type": type,
        "notes": notes or "",
        "toothNumber": toothNumber,
        "originalFilename": file.filename,
        "storedFilename": stored_filename,
        "filePath": stored_path,
        "fileSize": len(content),
        "mimeType": file.content_type,
        "createdAt": now,
        "updatedAt": now
    }

    result = await db.xrays.insert_one(xray_doc)
    xray_doc["_id"] = result.inserted_id

    ip_address = request.client.host if request.client else None
    await log_audit_event(
        db=db,
        action="XRAY_ACCESS",
        entity="XRay",
        entity_id=str(result.inserted_id),
        user=current_user,
        details={"action": "UPLOAD", "patientId": patientId, "filename": file.filename},
        ip_address=ip_address
    )

    serialized = serialize_doc(xray_doc)
    serialized["url"] = f"/api/xrays/{result.inserted_id}/file"
    return {"success": True, "data": serialized}


@router.get("/patient/{patient_id}", status_code=status.HTTP_200_OK)
async def get_patient_xrays(
    patient_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database)
):
    if not ObjectId.is_valid(patient_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid patient ID")

    raw_xrays = await db.xrays.find({"patientId": ObjectId(patient_id)}).sort("createdAt", -1).to_list(length=100)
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

    xray = await db.xrays.find_one({"_id": ObjectId(xray_id)})
    if not xray or not os.path.exists(xray.get("filePath", "")):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="X-Ray file not found")

    ip_address = request.client.host if request.client else None
    await log_audit_event(
        db=db,
        action="XRAY_ACCESS",
        entity="XRay",
        entity_id=xray_id,
        user=current_user,
        details={"action": "VIEW_STREAM"},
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
    current_user: dict = Depends(require_roles("admin", "dentist")),
    db: AsyncDatabase = Depends(get_database)
):
    if not ObjectId.is_valid(xray_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="X-Ray record not found")

    xray = await db.xrays.find_one({"_id": ObjectId(xray_id)})
    if not xray:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="X-Ray record not found")

    if os.path.exists(xray.get("filePath", "")):
        try:
            os.remove(xray["filePath"])
        except Exception:
            pass

    await db.xrays.delete_one({"_id": ObjectId(xray_id)})

    ip_address = request.client.host if request.client else None
    await log_audit_event(
        db=db,
        action="DELETE",
        entity="XRay",
        entity_id=xray_id,
        user=current_user,
        details={"originalFilename": xray.get("originalFilename")},
        ip_address=ip_address
    )

    return {"success": True, "data": {}}
