# Endpoint Matrix — DentCare Node.js Backend

> Generated during Phase A audit. Source of truth for contract parity.

---

## 1. Auth Routes (`/api/auth`) — `routes/auth.js` → `controllers/authController.js`

| # | Method | Path | Auth | Roles | Request Schema | Response Shape | Status Codes | Pagination / Filter | Controller Fn | Models | Frontend Caller |
|---|--------|------|------|-------|----------------|----------------|--------------|---------------------|---------------|--------|-----------------|
| A1 | POST | `/api/auth/register` | ❌ None | Public | `{ name: str(required), email: str(required, email), password: str(required, min 6), role?: enum, phone?: str, specialization?: str }` | `{ success: true, token: str, user: { id, name, email, role, avatar } }` | 201 Created, 400 (validation / duplicate) | — | `register` | User | `authService.register()` → `AuthContext.register()` → `Register.jsx` |
| A2 | POST | `/api/auth/login` | ❌ None | Public | `{ email: str(required, email), password: str(required) }` | `{ success: true, token: str, user: { id, name, email, role, avatar } }` | 200 OK, 400 (validation), 401 (bad creds) | — | `login` | User | `authService.login()` → `AuthContext.login()` → `Login.jsx` |
| A3 | GET | `/api/auth/me` | ✅ Bearer JWT | Any authenticated | — | `{ success: true, data: User }` | 200 OK, 401 | — | `getMe` | User | `authService.getProfile()` → `AuthContext.initAuth()` |
| A4 | PUT | `/api/auth/profile` | ✅ Bearer JWT | Any authenticated | `{ name?: str, phone?: str, avatar?: str }` | `{ success: true, data: User }` | 200 OK, 401 | — | `updateProfile` | User | `authService.updateProfile()` → `Profile.jsx` |

**Validation middleware**: `express-validator` body rules applied inline in route file. Validation errors → 400 with `{ success: false, errors: [{msg, param, location}...] }`.

---

## 2. Patient Routes (`/api/patients`) — `routes/patients.js` → `controllers/patientController.js`

All routes protected via `router.use(protect)`.

| # | Method | Path | Auth | Roles | Request Schema | Response Shape | Status Codes | Pagination / Filter | Controller Fn | Models | Frontend Caller |
|---|--------|------|------|-------|----------------|----------------|--------------|---------------------|---------------|--------|-----------------|
| P1 | GET | `/api/patients` | ✅ | Any authenticated | — | `{ success, count, pagination: {page,limit,skip,totalPages}, data: [Patient] }` | 200, 401 | `?page=&limit=&search=` (text search) | `getPatients` | Patient | `patientService.getAll()` → `Patients.jsx` |
| P2 | POST | `/api/patients` | ✅ | Any authenticated | `{ firstName(req), lastName(req), phone(req), email?, dateOfBirth?, gender?, address?, bloodGroup?, allergies?, medicalHistory?, emergencyContact?, patientNumber? }` | `{ success, data: Patient }` | 201, 400/500, 401 | — | `createPatient` | Patient | `patientService.create()` → `Patients.jsx` |
| P3 | GET | `/api/patients/:id` | ✅ | Any authenticated | — | `{ success, data: { ...Patient, stats: {treatments, appointments, xrays} } }` | 200, 404, 401 | — | `getPatient` | Patient, Treatment, Appointment, XRay | `patientService.getById()` → `PatientDetail.jsx` |
| P4 | PUT | `/api/patients/:id` | ✅ | Any authenticated | `{ ...updatable fields }` | `{ success, data: Patient }` | 200, 404, 401 | — | `updatePatient` | Patient | `patientService.update()` → `PatientDetail.jsx` |
| P5 | DELETE | `/api/patients/:id` | ✅ | admin, dentist | — | `{ success, data: {} }` | 200, 404, 401, 403 | — | `deletePatient` | Patient | `patientService.delete()` → `Patients.jsx` |
| P6 | GET | `/api/patients/:id/history` | ✅ | Any authenticated | — | `{ success, data: { treatments: [...], appointments: [...], xrays: [...] } }` | 200, 404, 401 | — | `getPatientHistory` | Patient, Treatment, Appointment, XRay | `patientService.getHistory()` → `PatientDetail.jsx` |

**Notes**:
- `registeredBy` is auto-set from `req.user.id` on create.
- `patientNumber` auto-generated via pre-save hook: `PT-YYYYMMDD-XXXX`.
- Get-by-ID response includes `stats` object with counts.
- Patient list populates `registeredBy` with `name email`.
- Patient detail populates `registeredBy` with `name`.
- History populates `dentist` with `name` on treatments and appointments.

---

## 3. Appointment Routes (`/api/appointments`) — `routes/appointments.js` → `controllers/appointmentController.js`

All routes protected via `router.use(protect)`.

| # | Method | Path | Auth | Roles | Request Schema | Response Shape | Status Codes | Pagination / Filter | Controller Fn | Models | Frontend Caller |
|---|--------|------|------|-------|----------------|----------------|--------------|---------------------|---------------|--------|-----------------|
| AP1 | GET | `/api/appointments/dentists` | ✅ | Any authenticated | — | `{ success, count, data: [User{name,email,specialization,phone}] }` | 200, 401 | — | `getDentists` | User (role=dentist, isActive=true) | `appointmentService.getDentists()` → `Appointments.jsx` |
| AP2 | GET | `/api/appointments` | ✅ | Any authenticated | — | `{ success, count, data: [Appointment] }` | 200, 401 | `?startDate=&endDate=&status=&dentist=&patient=` | `getAppointments` | Appointment | `appointmentService.getAll()` → `Appointments.jsx` |
| AP3 | POST | `/api/appointments` | ✅ | admin, dentist, receptionist | `{ patient(req), dentist?, date(req), startTime/time?, endTime?, type(req), notes?, status? }` | `{ success, data: Appointment }` | 201, 400 (conflict/no dentist), 401, 403 | — | `createAppointment` | Appointment, User | `appointmentService.create()` → `Appointments.jsx` |
| AP4 | GET | `/api/appointments/:id` | ✅ | Any authenticated | — | `{ success, data: Appointment(populated) }` | 200, 404, 401 | — | `getAppointment` | Appointment | `appointmentService.getById()` → `Appointments.jsx` |
| AP5 | PUT | `/api/appointments/:id` | ✅ | admin, dentist, receptionist | `{ ...updatable fields }` | `{ success, data: Appointment }` | 200, 404, 401, 403 | — | `updateAppointment` | Appointment | `appointmentService.update()` → `Appointments.jsx` |
| AP6 | DELETE | `/api/appointments/:id` | ✅ | admin, dentist | — | `{ success, data: {} }` | 200, 404, 401, 403 | — | `deleteAppointment` | Appointment | `appointmentService.delete()` → `Appointments.jsx` |
| AP7 | PUT | `/api/appointments/:id/status` | ✅ | admin, dentist, receptionist | `{ status: enum }` | `{ success, data: Appointment }` | 200, 404, 401, 403 | — | `updateAppointmentStatus` | Appointment | `appointmentService.updateStatus()` → `Appointments.jsx` |

**Business logic notes**:
- `createAppointment`: auto-assigns dentist from `req.user.id` if user is dentist and no dentist specified; falls back to first active dentist.
- Normalizes `time` → `startTime`; defaults to `09:00` if missing.
- Auto-calculates `endTime` = startTime + 30 min if missing.
- Conflict check: same dentist + same day + same startTime + status in [scheduled, confirmed].
- List populates `patient` (firstName, lastName, phone, email) and `dentist` (name, specialization).
- Detail populates full `patient`, `dentist` (name, specialization), `createdBy` (name).
- Sorted by `date startTime` ascending.

---

## 4. Treatment Routes (`/api/treatments`) — `routes/treatments.js` → `controllers/treatmentController.js`

All routes protected via `router.use(protect)`.

| # | Method | Path | Auth | Roles | Request Schema | Response Shape | Status Codes | Pagination / Filter | Controller Fn | Models | Frontend Caller |
|---|--------|------|------|-------|----------------|----------------|--------------|---------------------|---------------|--------|-----------------|
| T1 | GET | `/api/treatments` | ✅ | admin, dentist | — | `{ success, count, pagination, data: [Treatment] }` | 200, 401, 403 | `?patient=&dentist=&status=&page=&limit=` | `getTreatments` | Treatment | `treatmentService.getAll()` → `Treatments.jsx` |
| T2 | POST | `/api/treatments` | ✅ | admin, dentist | `{ patient(req), procedure(req), cost(req), teethNumbers?, diagnosis?, description?, medications?, notes?, images?, appointment?, status? }` | `{ success, data: Treatment }` | 201, 401, 403 | — | `createTreatment` | Treatment | `treatmentService.create()` → `Treatments.jsx` |
| T3 | GET | `/api/treatments/:id` | ✅ | admin, dentist | — | `{ success, data: Treatment(populated) }` | 200, 404, 401, 403 | — | `getTreatment` | Treatment | `treatmentService.getById()` → `Treatments.jsx` |
| T4 | PUT | `/api/treatments/:id` | ✅ | admin, dentist | `{ ...updatable fields }` | `{ success, data: Treatment }` | 200, 404, 401, 403 | — | `updateTreatment` | Treatment | `treatmentService.update()` → `Treatments.jsx` |

**Notes**:
- `dentist` auto-assigned from `req.user.id` if not provided.
- List populates `patient` (firstName, lastName), `dentist` (name). Sorted `-createdAt`.
- Detail populates full `patient`, `dentist`, `appointment`.

---

## 5. X-Ray Routes (`/api/xrays`) — `routes/xrays.js` → `controllers/xrayController.js`

All routes protected via `router.use(protect)`.

| # | Method | Path | Auth | Roles | Request Schema | Response Shape | Status Codes | Pagination / Filter | Controller Fn | Models | Frontend Caller |
|---|--------|------|------|-------|----------------|----------------|--------------|---------------------|---------------|--------|-----------------|
| X1 | GET | `/api/xrays` | ✅ | admin, dentist | — | `{ success, count, data: [XRay] }` | 200, 401, 403 | `?patient=&type=` | `getXRays` | XRay | `xrayService.getAll()` → `XRayVault.jsx` |
| X2 | POST | `/api/xrays/upload` | ✅ | admin, dentist | multipart: `file` (image), `patient(req)`, `type?`, `notes?`, `findings?`, `teethNumbers?(JSON string)`, `takenDate?` | `{ success, data: XRay }` | 201, 400 (no file), 401, 403 | — | `uploadXRay` | XRay | `xrayService.upload()` → `XRayVault.jsx` |
| X3 | GET | `/api/xrays/:id` | ✅ | admin, dentist | — | `{ success, data: XRay(populated) }` | 200, 404, 401, 403 | — | `getXRay` | XRay | `xrayService.getById()` → `XRayVault.jsx` |
| X4 | DELETE | `/api/xrays/:id` | ✅ | admin, dentist | — | `{ success, data: {} }` | 200, 404, 401, 403 | — | `deleteXRay` | XRay | `xrayService.delete()` → `XRayVault.jsx` |
| X5 | GET | `/api/xrays/patient/:patientId` | ✅ | admin, dentist | — | `{ success, count, data: [XRay] }` | 200, 401, 403 | — | `getPatientXRays` | XRay | `xrayService.getByPatient()` → `PatientDetail.jsx` |

**Notes**:
- Upload uses `multer.single('file')` middleware, writes to `uploads/xrays/`.
- `uploadedBy` auto-set from `req.user.id`.
- `imageUrl` stored as `/uploads/xrays/{filename}`.
- `teethNumbers` parsed from JSON string if present.
- Files served statically via `express.static('uploads')` — **security gap** (see issues.md).
- List sorted `-takenDate`. Populates `patient` (firstName, lastName) and `uploadedBy` (name).
- Delete removes file from disk + DB record.

---

## 6. Dashboard Routes (`/api/dashboard`) — `routes/dashboard.js` → `controllers/dashboardController.js`

All routes protected via `router.use(protect)`. No role restriction.

| # | Method | Path | Auth | Roles | Request Schema | Response Shape | Status Codes | Pagination / Filter | Controller Fn | Models | Frontend Caller |
|---|--------|------|------|-------|----------------|----------------|--------------|---------------------|---------------|--------|-----------------|
| D1 | GET | `/api/dashboard/stats` | ✅ | Any authenticated | — | `{ success, data: { totalPatients, totalAppointmentsToday, upcomingAppointmentsCount, totalDentists, totalTreatments, completedTreatments, totalXRays } }` | 200, 401 | — | `getStats` | Patient, Appointment, Treatment, XRay, User | `dashboardService.getStats()` → `Dashboard.jsx` |
| D2 | GET | `/api/dashboard/recent-appointments` | ✅ | Any authenticated | — | `{ success, data: [Appointment] }` (limit 10) | 200, 401 | — | `getRecentAppointments` | Appointment | `dashboardService.getRecentAppointments()` → `Dashboard.jsx` |
| D3 | GET | `/api/dashboard/treatment-trends` | ✅ | Any authenticated | — | `{ success, data: [{ _id: {year, month}, count, completed }] }` | 200, 401 | — | `getTreatmentTrends` | Treatment (aggregate) | `dashboardService.getTreatmentTrends()` → `Dashboard.jsx` |
| D4 | GET | `/api/dashboard/appointments-by-status` | ✅ | Any authenticated | — | `{ success, data: [{ _id: status, count }] }` | 200, 401 | — | `getAppointmentsByStatus` | Appointment (aggregate) | `dashboardService.getAppointmentsByStatus()` → `Dashboard.jsx` |

---

## 7. Admin Routes (`/api/admin`) — `routes/admin.js` → `controllers/adminController.js`

All routes protected + authorized `admin` only via `router.use(protect); router.use(authorize('admin'))`.

| # | Method | Path | Auth | Roles | Request Schema | Response Shape | Status Codes | Pagination / Filter | Controller Fn | Models | Frontend Caller |
|---|--------|------|------|-------|----------------|----------------|--------------|---------------------|---------------|--------|-----------------|
| AD1 | GET | `/api/admin/users` | ✅ | admin | — | `{ success, count, pagination, data: [User(-password)] }` | 200, 401, 403 | `?page=&limit=` | `getUsers` | User | `adminService.getUsers()` → `AdminPanel.jsx` |
| AD2 | PUT | `/api/admin/users/:id/role` | ✅ | admin | `{ role: enum }` | `{ success, data: User(-password) }` | 200, 400 (self), 404, 401, 403 | — | `updateUserRole` | User | `adminService.updateUserRole()` → `AdminPanel.jsx` |
| AD3 | DELETE | `/api/admin/users/:id` | ✅ | admin | — | `{ success, data: User(-password) }` | 200, 400 (self), 404, 401, 403 | — | `deleteUser` | User | `adminService.deleteUser()` → `AdminPanel.jsx` |
| AD4 | GET | `/api/admin/user-stats` | ✅ | admin | — | `{ success, data: [{ _id: role, count }] }` | 200, 401, 403 | — | `getUserStats` | User (aggregate) | `adminService.getUserStats()` → `AdminPanel.jsx` |

**Notes**:
- `deleteUser` is a **soft delete** (sets `isActive: false`), not a hard delete.
- `updateUserRole` blocks self-role-change.
- `deleteUser` blocks self-deletion.

---

## 8. AI Routes (`/api/ai`) — `routes/ai.js` → `controllers/aiController.js`

All routes protected via `router.use(protect)`. No role restriction.

| # | Method | Path | Auth | Roles | Request Schema | Response Shape | Status Codes | Pagination / Filter | Controller Fn | Models | Frontend Caller |
|---|--------|------|------|-------|----------------|----------------|--------------|---------------------|---------------|--------|-----------------|
| AI1 | POST | `/api/ai/analyze-symptoms` | ✅ | Any authenticated | `{ symptoms(req), patientAge?, medicalHistory?, teethNumbers? }` | `{ success, source: "gemini-1.5-flash" or "dentcare-clinical-rule-engine", data: { differentialDiagnosis, recommendedProcedures, suggestedMedications, patientPostCareInstructions, urgencyLevel } }` | 200, 400 (no symptoms), 401 | — | `analyzeSymptoms` | — (external API) | `aiService.analyzeSymptoms()` → `Dashboard.jsx` |
| AI2 | POST | `/api/ai/interpret-xray` | ✅ | Any authenticated | `{ xrayType?, teethNumbers?, clinicalNotes? }` | `{ success, data: { xrayType, teethEvaluated, suggestedFindings, clinicalRecommendations, radiologicalQualityScore, disclaimer } }` | 200, 401 | — | `interpretXRay` | — (rule-based only) | `aiService.interpretXRay()` → `XRayVault.jsx` |
| AI3 | POST | `/api/ai/send-reminder` | ✅ | Any authenticated | `{ patientName?, phone(req), appointmentDate(req), appointmentTime?, doctorName?, channel? }` | `{ success, data: { messageId, recipient, channel, status, dispatchedAt, content } }` | 200, 400 (missing phone/date), 401 | — | `sendAppointmentReminder` | — (simulated) | `aiService.sendReminder()` → `Appointments.jsx` |

---

## Response Envelope Convention

All responses follow this envelope:
```json
{
  "success": true|false,
  "data": <object|array>,
  "count": <number>,           // present on list endpoints
  "pagination": { "page", "limit", "skip", "totalPages" },  // present when paginated
  "token": "<jwt>",            // only on auth endpoints
  "user": { "id", "name", "email", "role", "avatar" },  // only on auth endpoints
  "error": "<message>",        // present on failure
  "errors": [<array>],         // present on validation failure (express-validator)
  "source": "<string>",        // present on AI endpoints
  "stack": "<string>"          // present in development mode on 500 errors
}
```

## Error Response Shapes

1. **Validation errors** (express-validator): `400 { success: false, errors: [{msg, param, location, ...}] }`
2. **Domain errors** (controller-level): `400|404 { success: false, error: "message" }`
3. **Auth errors**: `401 { success: false, error: "Not authorized..." }`
4. **RBAC errors**: `403 { success: false, error: "User role '...' is not authorized..." }`
5. **Global error handler** (errorHandler.js):
   - CastError (bad ObjectId) → `404 { success: false, error: "Resource not found with id of ..." }`
   - Duplicate key (11000) → `400 { success: false, error: "Duplicate field value entered" }`
   - ValidationError → `400 { success: false, error: "joined validation messages" }`
   - Default → `500 { success: false, error: "Server Error", stack?: "..." }`
