# DentCare Data Model Audit (Phase 1)

> Audit of all 6 MongoDB / Mongoose collections in `server/models/`.

---

## 1. User Model (`server/models/User.js`)

**Collection**: `users`

| Field | Type | Required | Default | Unique | Index | Constraints & Notes |
|---|---|---|---|---|---|---|
| `_id` | ObjectId | Auto | — | Yes | Primary | MongoDB standard |
| `name` | String | Yes | — | No | No | Trimmed string |
| `email` | String | Yes | — | Yes | Unique | Lowercase, email regex validation |
| `password` | String | Yes | — | No | No | `minlength: 6`, `select: false` (hidden by default) |
| `role` | String | Yes | `'patient'` | No | No | Enum: `['admin', 'dentist', 'receptionist', 'patient']` |
| `phone` | String | No | — | No | No | Contact phone |
| `specialization` | String | No | — | No | No | Clinical domain for dentists |
| `avatar` | String | No | `''` | No | No | Avatar URL |
| `isActive` | Boolean | No | `true` | No | No | Soft-delete and active state |
| `clinicId` | String | No | — | No | No | **Audit Gap**: Currently missing from User schema in Node |
| `createdAt` | Date | No | `Date.now` | No | No | Timestamp |

### Hooks & Methods:
- **`pre('save')`**: Hashes password using `bcrypt.genSalt(12)` when modified.
- **`getSignedJwtToken()`**: Signs JWT containing `{ id: this._id, role: this.role }` with expiry `process.env.JWT_EXPIRE || '7d'`.
- **`matchPassword(entered)`**: Compares entered plaintext against bcrypt hash using `bcrypt.compare`.

---

## 2. Patient Model (`server/models/Patient.js`)

**Collection**: `patients`

| Field | Type | Required | Default | Unique | Index | Constraints & Notes |
|---|---|---|---|---|---|---|
| `_id` | ObjectId | Auto | — | Yes | Primary | MongoDB standard |
| `firstName` | String | Yes | — | No | Text / Comp | Required |
| `lastName` | String | Yes | — | No | Text / Comp | Required |
| `email` | String | No | — | No | Text | Lowercase, email regex |
| `phone` | String | Yes | — | No | Text | Primary patient contact |
| `dateOfBirth` | Date | No | — | No | No | Birth date |
| `gender` | String | No | — | No | No | Enum: `['male', 'female', 'other']` |
| `address` | Object | No | `{}` | No | No | Sub-fields: `street`, `city`, `state`, `zipCode` |
| `bloodGroup` | String | No | — | No | No | Enum: `['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-']` |
| `allergies` | [String] | No | `[]` | No | No | Array of allergy tags |
| `medicalHistory` | String | No | — | No | No | Free-form summary of conditions |
| `emergencyContact` | Object | No | `{}` | No | No | Sub-fields: `name`, `phone`, `relation` |
| `registeredBy` | ObjectId | No | — | No | No | Ref `User` |
| `patientNumber` | String | No | Auto | Yes | Sparse | Format: `PT-YYYYMMDD-XXXX` |
| `clinicId` | String | No | `'CLINIC-MAIN'` | No | Index | Multi-tenant tenant identifier |
| `createdAt` | Date | No | `Date.now` | No | No | Timestamp |

### Virtuals & Hooks:
- **Virtual `fullName`**: Concatenates `${this.firstName} ${this.lastName}`.
- **`pre('save')`**: Automatically generates `patientNumber` on new document creation by counting today's records and formatting `PT-YYYYMMDD-XXXX`.
- **Indexes**: Compound index `{ firstName: 1, lastName: 1 }`; Text index on `{ firstName, lastName, email, phone }`.

---

## 3. Appointment Model (`server/models/Appointment.js`)

**Collection**: `appointments`

| Field | Type | Required | Default | Unique | Index | Constraints & Notes |
|---|---|---|---|---|---|---|
| `_id` | ObjectId | Auto | — | Yes | Primary | MongoDB standard |
| `patient` | ObjectId | Yes | — | No | Index | Ref `Patient` |
| `dentist` | ObjectId | Yes | — | No | Compound | Ref `User` |
| `date` | Date | Yes | — | No | Compound | Appointment day |
| `startTime` | String | Yes | — | No | No | Format `HH:mm` (e.g. `'09:00'`) |
| `endTime` | String | Yes | — | No | No | Format `HH:mm` (e.g. `'09:30'`) |
| `type` | String | Yes | — | No | No | Enum: `['checkup', 'cleaning', 'filling', 'extraction', 'root-canal', 'crown', 'braces', 'whitening', 'implant', 'other']` |
| `status` | String | No | `'scheduled'` | No | Index | Enum: `['scheduled', 'confirmed', 'in-progress', 'completed', 'cancelled', 'no-show']` |
| `notes` | String | No | — | No | No | Clinical / booking notes |
| `createdBy` | ObjectId | No | — | No | No | Ref `User` |
| `clinicId` | String | No | `'CLINIC-MAIN'` | No | Index | Multi-tenant tenant identifier |
| `createdAt` | Date | No | `Date.now` | No | No | Timestamp |

### Indexes:
- Compound: `{ dentist: 1, date: 1 }`
- Single: `{ patient: 1 }`, `{ status: 1 }`, `{ clinicId: 1 }`

---

## 4. Treatment Model (`server/models/Treatment.js`)

**Collection**: `treatments`

| Field | Type | Required | Default | Unique | Index | Constraints & Notes |
|---|---|---|---|---|---|---|
| `_id` | ObjectId | Auto | — | Yes | Primary | MongoDB standard |
| `patient` | ObjectId | Yes | — | No | Index | Ref `Patient` |
| `appointment`| ObjectId | No | — | No | No | Ref `Appointment` |
| `dentist` | ObjectId | Yes | — | No | Index | Ref `User` |
| `teethNumbers`| [Number]| No | `[]` | No | No | Tooth numbers (Universal 1–32) |
| `procedure` | String | Yes | — | No | No | Procedure name / title |
| `description`| String | No | — | No | No | Detailed clinical notes |
| `diagnosis` | String | No | — | No | No | Clinical diagnosis |
| `medications`| [Object] | No | `[]` | No | No | Sub-fields: `name`, `dosage`, `duration` |
| `cost` | Number | Yes | `0` | No | No | Currency amount |
| `status` | String | No | `'planned'` | No | No | Enum: `['planned', 'in-progress', 'completed']` |
| `notes` | String | No | — | No | No | Additional notes |
| `images` | [String] | No | `[]` | No | No | URLs or file paths |
| `clinicId` | String | No | `'CLINIC-MAIN'` | No | Index | Multi-tenant tenant identifier |
| `createdAt` | Date | No | `Date.now` | No | No | Timestamp |

---

## 5. XRay Model (`server/models/XRay.js`)

**Collection**: `xrays`

| Field | Type | Required | Default | Unique | Index | Constraints & Notes |
|---|---|---|---|---|---|---|
| `_id` | ObjectId | Auto | — | Yes | Primary | MongoDB standard |
| `patient` | ObjectId | Yes | — | No | Index | Ref `Patient` |
| `uploadedBy` | ObjectId | Yes | — | No | No | Ref `User` |
| `imageUrl` | String | Yes | — | No | No | Relative path (e.g. `/uploads/xrays/...`) |
| `originalName`| String | No | — | No | No | Original client filename |
| `type` | String | No | `'other'` | No | No | Enum: `['panoramic', 'periapical', 'bitewing', 'cephalometric', 'cbct', 'occlusal', 'other']` |
| `teethNumbers`| [Number]| No | `[]` | No | No | Associated tooth numbers |
| `notes` | String | No | — | No | No | Notes |
| `findings` | String | No | — | No | No | Radiologist / dentist findings |
| `takenDate` | Date | No | `Date.now` | No | No | Date X-ray was captured |
| `clinicId` | String | No | `'CLINIC-MAIN'` | No | Index | Multi-tenant tenant identifier |
| `createdAt` | Date | No | `Date.now` | No | No | Timestamp |

---

## 6. AuditLog Model (`server/models/AuditLog.js`)

**Collection**: `auditlogs`

| Field | Type | Required | Default | Unique | Index | Constraints & Notes |
|---|---|---|---|---|---|---|
| `_id` | ObjectId | Auto | — | Yes | Primary | MongoDB standard |
| `user` | ObjectId | No | — | No | Index | Ref `User` |
| `action` | String | Yes | — | No | Compound | e.g. `CREATE_PATIENT`, `UPLOAD_XRAY`, `LOGIN` |
| `resourceType`| String | Yes | — | No | Compound | `Patient`, `Appointment`, `Treatment`, `XRay`, `User` |
| `resourceId` | ObjectId | No | — | No | No | Targeted entity ID |
| `details` | Mixed | No | — | No | No | Contextual metadata / audit payload |
| `ipAddress` | String | No | — | No | No | Client IP address |
| `clinicId` | String | No | `'CLINIC-MAIN'` | No | Index | Multi-tenant tenant identifier |
| `createdAt` | Date | No | `Date.now` | No | Index | Descending sort index |

---

## Multi-Tenant Scoping Analysis
- **Enforced via schema default**: `Patient`, `Appointment`, `Treatment`, `XRay`, `AuditLog` all define `clinicId: { type: String, default: 'CLINIC-MAIN', index: true }`.
- **Node Backend Defect**: The Express controllers did **not** filter by `req.user.clinicId` during `find()` or `countDocuments()`, allowing multi-tenant cross-talk.
- **FastAPI Target Requirement**: All repository queries must strictly inject `{ clinicId: current_user.clinicId }`.
