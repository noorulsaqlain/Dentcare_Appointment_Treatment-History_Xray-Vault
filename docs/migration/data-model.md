# Data Model Audit — DentCare Mongoose Models

> Phase A audit of all MongoDB/Mongoose models.

---

## 1. User (`server/models/User.js`)

**Collection**: `users`

| Field | Type | Required | Default | Unique | Indexed | Constraints / Notes |
|-------|------|----------|---------|--------|---------|---------------------|
| `_id` | ObjectId | auto | auto | ✅ | ✅ (PK) | — |
| `name` | String | ✅ | — | ❌ | ❌ | Validation msg: "Please add a name" |
| `email` | String | ✅ | — | ✅ | ✅ (unique) | `lowercase: true`, regex validated |
| `password` | String | ✅ | — | ❌ | ❌ | `minlength: 6`, `select: false` (excluded from queries by default) |
| `role` | String (enum) | ❌ | `'patient'` | ❌ | ❌ | Values: `admin`, `dentist`, `receptionist`, `patient` |
| `phone` | String | ❌ | — | ❌ | ❌ | — |
| `specialization` | String | ❌ | — | ❌ | ❌ | Used for dentists |
| `avatar` | String | ❌ | `''` | ❌ | ❌ | — |
| `isActive` | Boolean | ❌ | `true` | ❌ | ❌ | Soft-delete flag |
| `createdAt` | Date | ❌ | `Date.now` | ❌ | ❌ | — |

**Hooks**:
- `pre('save')`: If password modified → hash with bcrypt, salt rounds = **12**

**Methods**:
- `getSignedJwtToken()`: Signs JWT with `{ id: this._id, role: this.role }`, expiry from `JWT_EXPIRE` env (default `7d`)
- `matchPassword(enteredPassword)`: Compares via `bcrypt.compare()`

**Virtuals**: None

**Relations**:
- Referenced by: Appointment.dentist, Appointment.createdBy, Treatment.dentist, XRay.uploadedBy, Patient.registeredBy, AuditLog.user

**clinicId scoping**: ❌ **NOT PRESENT** — users are global entities

**Indexes**: Only the built-in unique index on `email`.

---

## 2. Patient (`server/models/Patient.js`)

**Collection**: `patients`

| Field | Type | Required | Default | Unique | Indexed | Constraints / Notes |
|-------|------|----------|---------|--------|---------|---------------------|
| `_id` | ObjectId | auto | auto | ✅ | ✅ (PK) | — |
| `firstName` | String | ✅ | — | ❌ | ✅ (compound) | — |
| `lastName` | String | ✅ | — | ❌ | ✅ (compound) | — |
| `email` | String | ❌ | — | ❌ | ✅ (text) | `lowercase: true`, regex validated |
| `phone` | String | ✅ | — | ❌ | ✅ (text) | — |
| `dateOfBirth` | Date | ❌ | — | ❌ | ❌ | — |
| `gender` | String (enum) | ❌ | — | ❌ | ❌ | Values: `male`, `female`, `other` |
| `address` | Object | ❌ | — | ❌ | ❌ | `{ street, city, state, zipCode }` (all String) |
| `bloodGroup` | String (enum) | ❌ | — | ❌ | ❌ | Values: `A+`, `A-`, `B+`, `B-`, `AB+`, `AB-`, `O+`, `O-` |
| `allergies` | [String] | ❌ | — | ❌ | ❌ | — |
| `medicalHistory` | String | ❌ | — | ❌ | ❌ | — |
| `emergencyContact` | Object | ❌ | — | ❌ | ❌ | `{ name, phone, relation }` (all String) |
| `registeredBy` | ObjectId (ref User) | ❌ | — | ❌ | ❌ | — |
| `patientNumber` | String | ❌ | auto-gen | ✅ sparse | ✅ (unique sparse) | Format: `PT-YYYYMMDD-XXXX` |
| `clinicId` | String | ❌ | `'CLINIC-MAIN'` | ❌ | ✅ | Multi-tenant key |
| `createdAt` | Date | ❌ | `Date.now` | ❌ | ❌ | — |

**Hooks**:
- `pre('save')`: If new and no `patientNumber` → auto-generate as `PT-{YYYYMMDD}-{XXXX}` based on count of patients created today

**Virtuals**:
- `fullName` → `${firstName} ${lastName}` (enabled via `toJSON/toObject: { virtuals: true }`)

**Indexes**:
- `{ firstName: 1, lastName: 1 }` — compound ascending
- `{ firstName: 'text', lastName: 'text', email: 'text', phone: 'text' }` — compound text index
- `{ clinicId: 1 }` — from field definition
- `{ patientNumber: 1 }` — unique sparse

---

## 3. Appointment (`server/models/Appointment.js`)

**Collection**: `appointments`

| Field | Type | Required | Default | Unique | Indexed | Constraints / Notes |
|-------|------|----------|---------|--------|---------|---------------------|
| `_id` | ObjectId | auto | auto | ✅ | ✅ (PK) | — |
| `patient` | ObjectId (ref Patient) | ✅ | — | ❌ | ✅ (compound) | — |
| `dentist` | ObjectId (ref User) | ✅ | — | ❌ | ✅ (compound) | — |
| `date` | Date | ✅ | — | ❌ | ✅ (compound) | — |
| `startTime` | String | ✅ | — | ❌ | ❌ | Format: `HH:MM` (e.g. `'09:00'`) |
| `endTime` | String | ✅ | — | ❌ | ❌ | Format: `HH:MM` |
| `type` | String (enum) | ✅ | — | ❌ | ❌ | Values: `checkup`, `cleaning`, `filling`, `extraction`, `root-canal`, `crown`, `braces`, `whitening`, `implant`, `other` |
| `status` | String (enum) | ❌ | `'scheduled'` | ❌ | ✅ | Values: `scheduled`, `confirmed`, `in-progress`, `completed`, `cancelled`, `no-show` |
| `notes` | String | ❌ | — | ❌ | ❌ | — |
| `createdBy` | ObjectId (ref User) | ❌ | — | ❌ | ❌ | — |
| `clinicId` | String | ❌ | `'CLINIC-MAIN'` | ❌ | ✅ | Multi-tenant key |
| `createdAt` | Date | ❌ | `Date.now` | ❌ | ❌ | — |

**Hooks**: None

**Virtuals**: None

**Indexes**:
- `{ dentist: 1, date: 1 }` — compound (conflict detection)
- `{ patient: 1 }` — single
- `{ status: 1 }` — single
- `{ clinicId: 1 }` — from field definition

---

## 4. Treatment (`server/models/Treatment.js`)

**Collection**: `treatments`

| Field | Type | Required | Default | Unique | Indexed | Constraints / Notes |
|-------|------|----------|---------|--------|---------|---------------------|
| `_id` | ObjectId | auto | auto | ✅ | ✅ (PK) | — |
| `patient` | ObjectId (ref Patient) | ✅ | — | ❌ | ✅ | — |
| `appointment` | ObjectId (ref Appointment) | ❌ | — | ❌ | ❌ | — |
| `dentist` | ObjectId (ref User) | ✅ | — | ❌ | ✅ | — |
| `teethNumbers` | [Number] | ❌ | — | ❌ | ❌ | Tooth numbering 1-32 |
| `procedure` | String | ✅ | — | ❌ | ❌ | — |
| `description` | String | ❌ | — | ❌ | ❌ | — |
| `diagnosis` | String | ❌ | — | ❌ | ❌ | — |
| `medications` | [{ name, dosage, duration }] | ❌ | — | ❌ | ❌ | Sub-document array |
| `cost` | Number | ✅ | `0` | ❌ | ❌ | — |
| `status` | String (enum) | ❌ | `'planned'` | ❌ | ❌ | Values: `planned`, `in-progress`, `completed` |
| `notes` | String | ❌ | — | ❌ | ❌ | — |
| `images` | [String] | ❌ | — | ❌ | ❌ | URLs or file paths |
| `clinicId` | String | ❌ | `'CLINIC-MAIN'` | ❌ | ✅ | Multi-tenant key |
| `createdAt` | Date | ❌ | `Date.now` | ❌ | ❌ | — |

**Hooks**: None  
**Virtuals**: None

**Indexes**:
- `{ patient: 1 }` — single
- `{ dentist: 1 }` — single
- `{ clinicId: 1 }` — from field definition

---

## 5. XRay (`server/models/XRay.js`)

**Collection**: `xrays`

| Field | Type | Required | Default | Unique | Indexed | Constraints / Notes |
|-------|------|----------|---------|--------|---------|---------------------|
| `_id` | ObjectId | auto | auto | ✅ | ✅ (PK) | — |
| `patient` | ObjectId (ref Patient) | ✅ | — | ❌ | ✅ | — |
| `uploadedBy` | ObjectId (ref User) | ✅ | — | ❌ | ❌ | — |
| `imageUrl` | String | ✅ | — | ❌ | ❌ | Stored as `/uploads/xrays/{filename}` |
| `originalName` | String | ❌ | — | ❌ | ❌ | — |
| `type` | String (enum) | ❌ | `'other'` | ❌ | ❌ | Values: `panoramic`, `periapical`, `bitewing`, `cephalometric`, `cbct`, `occlusal`, `other` |
| `teethNumbers` | [Number] | ❌ | — | ❌ | ❌ | — |
| `notes` | String | ❌ | — | ❌ | ❌ | — |
| `findings` | String | ❌ | — | ❌ | ❌ | — |
| `takenDate` | Date | ❌ | `Date.now` | ❌ | ❌ | — |
| `clinicId` | String | ❌ | `'CLINIC-MAIN'` | ❌ | ✅ | Multi-tenant key |
| `createdAt` | Date | ❌ | `Date.now` | ❌ | ❌ | — |

**Hooks**: None  
**Virtuals**: None

**Indexes**:
- `{ patient: 1 }` — single
- `{ clinicId: 1 }` — from field definition

**Note**: Model in code has `occlusal` in enum but SRS/Week 9 doc does not list it. Week 9 doc references `tiff` in file filter but code uses `gif` instead. The XRay model field is `uploadedBy` but Week 9 doc shows `dentist` — code is the source of truth.

---

## 6. AuditLog (`server/models/AuditLog.js`)

**Collection**: `auditlogs`

| Field | Type | Required | Default | Unique | Indexed | Constraints / Notes |
|-------|------|----------|---------|--------|---------|---------------------|
| `_id` | ObjectId | auto | auto | ✅ | ✅ (PK) | — |
| `user` | ObjectId (ref User) | ❌ | — | ❌ | ✅ | — |
| `action` | String | ✅ | — | ❌ | ✅ (compound) | e.g. `CREATE_PATIENT`, `SYSTEM_SEED`, `LOGIN` |
| `resourceType` | String | ✅ | — | ❌ | ✅ (compound) | e.g. `Patient`, `System` |
| `resourceId` | ObjectId | ❌ | — | ❌ | ❌ | — |
| `details` | Mixed | ❌ | — | ❌ | ❌ | — |
| `ipAddress` | String | ❌ | — | ❌ | ❌ | — |
| `clinicId` | String | ❌ | `'CLINIC-MAIN'` | ❌ | ✅ | Multi-tenant key |
| `createdAt` | Date | ❌ | `Date.now` | ❌ | ✅ (desc) | — |

**Hooks**: None  
**Virtuals**: None

**Indexes**:
- `{ user: 1 }` — single
- `{ resourceType: 1, action: 1 }` — compound
- `{ createdAt: -1 }` — descending
- `{ clinicId: 1 }` — from field definition

---

## Serialization Notes (critical for parity)

1. **`_id` vs `id`**: Mongoose `toJSON` by default includes both `_id` (ObjectId) and `id` (string). Patient model has `toJSON: { virtuals: true }` which also adds `id`. Frontend accesses both `_id` and `id` interchangeably.
2. **ObjectId serialization**: Mongoose serializes ObjectId to 24-char hex string in JSON.
3. **Date serialization**: Mongoose serializes Date as ISO 8601 string (e.g. `"2026-10-30T00:00:00.000Z"`).
4. **`null` vs missing**: Fields not set are omitted from JSON entirely by Mongoose defaults (not `null`).
5. **Virtual fields**: Only Patient has virtuals (`fullName`, `id`) enabled via schema options.
6. **Password exclusion**: User.password has `select: false` — excluded unless explicitly `.select('+password')`.

---

## Missing Models (SRS vs Implementation)

| SRS Entity | Status | Notes |
|------------|--------|-------|
| Invoice | ❌ **NOT IMPLEMENTED** | SRS FR-07, Week 4 ERD shows Invoice model. Not in codebase. `generateInvoiceNumber()` exists in helpers but unused. |
| Prescription | ❌ **NOT IMPLEMENTED** | SRS mentions prescriptions but no separate model. Medications are embedded in Treatment as sub-documents. |
| Notification | ❌ **NOT IMPLEMENTED** | SRS mentions notifications. Only simulated in `aiController.sendAppointmentReminder()`. |
