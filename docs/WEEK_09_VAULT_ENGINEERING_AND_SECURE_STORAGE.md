# 📑 Week 9: Dental X-Ray Vault & Secure Storage Engineering
**Project Code:** PTUT-PRJ-060  
**Project Title:** DentCare – Dental Clinic Appointment, Treatment History & X-Ray Vault  
**Academic Milestone:** Week 9 of 12  

---

## 1. Executive Summary & Objective
Week 9 implements the core differentiating module of the DentCare platform: the **Digital Dental X-Ray Vault**. Dental practitioners rely heavily on high-resolution radiographic records (intraoral and extraoral) to diagnose interproximal caries, periodontal bone loss, endodontic lesions, and impacted teeth. Week 9 engineers a multi-part upload pipeline, metadata indexing engine, high-contrast radiographic lightbox viewer, and access-controlled file vault.

```
========================================================================================
                      X-RAY VAULT INGESTION & RETRIEVAL PIPELINE
========================================================================================
[Client Upload: XRayVault.jsx]
       │ Multipart form-data: Image Binary + Metadata { patient, type, dateTaken, findings }
       ▼
[Express Multer Pipeline: server/middleware/upload.js]
       ├── Validate MIME Type: image/jpeg, image/png, image/tiff, image/dicom
       ├── Validate File Size: Limit <= 10 Megabytes
       └── Sanitize Filename: xray-{timestamp}-{randomHash}.{ext}
       ▼
[Local / Cloud Vault Directory: server/uploads/xrays/]
       │ Written to encrypted storage volume
       ▼
[MongoDB Metadata Document: server/models/XRay.js]
       │ Records imageUrl, patient ID, dentist ID, modality type, findings, clinicId
       ▼
[Chairside Lightbox Viewer]
       └── High-definition rendering with grayscale contrast boost and clinical annotations
========================================================================================
```

---

## 2. Radiograph Modality Taxonomy & Classification

DentCare indexes radiographs across standardized clinical imaging modalities:

| Modality Type | Field of View (FOV) | Primary Diagnostic Indication | Clinical Value |
|---|---|---|---|
| **Periapical (PA)** | 1–3 individual teeth from crown to root apex | Periapical abscess, root fracture, endodontic obturation quality | Micro-level root analysis |
| **Bitewing (BW)** | Maxillary and mandibular crowns in occlusion | Interproximal dental caries, alveolar crest bone levels | Early decay detection |
| **Panoramic (OPG)** | Complete maxilla, mandible, dentition, TMJ, and sinuses | Third molar impaction, orthodontic planning, cysts/tumors | Broad jaw overview |
| **Cephalometric** | Full lateral craniofacial profile | Orthodontic skeletal assessment, facial growth analysis | Skeletal-dental relationship |
| **CBCT** | 3D Cone Beam Computed Tomography | Implant site dimensions, nerve canal tracing, complex anatomy | Volumetric 3D planning |

---

## 3. Storage Pipeline & Middleware Engineering

### 3.1 Multer Disk Storage Configuration (`server/middleware/upload.js`)
```javascript
const multer = require('multer');
const path = require('path');

const storage = multer.diskStorage({
  destination: function(req, file, cb) {
    cb(null, 'uploads/xrays/');
  },
  filename: function(req, file, cb) {
    const uniqueSuffix = Date.now() + '-' + Math.round(Math.random() * 1E9);
    const ext = path.extname(file.originalname).toLowerCase();
    cb(null, `xray-${uniqueSuffix}${ext}`);
  }
});

const fileFilter = (req, file, cb) => {
  const allowedTypes = /jpeg|jpg|png|webp|tiff|dicom/;
  const ext = path.extname(file.originalname).toLowerCase().replace('.', '');
  const mime = file.mimetype;

  if (allowedTypes.test(ext) || allowedTypes.test(mime)) {
    cb(null, true);
  } else {
    cb(new Error('Only dental radiographic images (JPEG, PNG, TIFF, DICOM) are permitted!'), false);
  }
};

const upload = multer({
  storage,
  limits: { fileSize: 10 * 1024 * 1024 }, // 10MB limit
  fileFilter
});

module.exports = upload;
```

---

## 4. Metadata Model Specification (`server/models/XRay.js`)

```javascript
const mongoose = require('mongoose');

const XRaySchema = new mongoose.Schema({
  patient: {
    type: mongoose.Schema.Types.ObjectId,
    ref: 'Patient',
    required: true,
    index: true
  },
  dentist: {
    type: mongoose.Schema.Types.ObjectId,
    ref: 'User'
  },
  imageUrl: {
    type: String,
    required: true
  },
  type: {
    type: String,
    enum: ['periapical', 'bitewing', 'panoramic', 'cephalometric', 'cbct', 'other'],
    required: true
  },
  takenDate: {
    type: Date,
    default: Date.now
  },
  notes: {
    type: String
  },
  findings: {
    type: String // Diagnostic observations recorded by attending clinician
  },
  clinicId: {
    type: String,
    default: 'CLINIC-MAIN',
    index: true
  },
  createdAt: {
    type: Date,
    default: Date.now
  }
});

module.exports = mongoose.model('XRay', XRaySchema);
```

---

## 5. Chairside Lightbox Viewer Engineering
The client-side inspection viewer is optimized for diagnostic viewing:
- **Optical Optimization:** Images render within a dark lightbox frame (`bg-slate-950`) with contrast enhancement (`contrast-125 filter grayscale`) to accentuate subtle density differences between enamel, dentin, and radiolucent pulp cavities.
- **Diagnostic Panel:** Displays patient full name, date of exposure, modality badge, and clinician's diagnostic findings side-by-side with the high-resolution image.
- **Fallback Resilience:** Implements automated fallback image loading via `onError` hooks to prevent broken image placeholders in demonstration and offline environments.

---

## 6. Week 9 Verification Gate & Quality Audit
1. **Upload Integrity:** Verified that 5MB+ radiograph files stream and write to disk without memory spikes or worker thread stalls.
2. **FileType Rejection:** Executed test uploading `.exe` and `.sh` scripts; verified pipeline terminates with HTTP 400 error.
3. **Patient Indexing:** Verified that querying `/api/xrays?patient={id}` returns only radiographs belonging to the requested patient record.
4. **Access Control:** Verified that only users with role `admin` or `dentist` can trigger image uploads or deletions.
