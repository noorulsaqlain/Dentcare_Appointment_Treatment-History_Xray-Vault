# Issues Audit — DentCare

> Phase A audit of existing bugs, incomplete features, and security gaps.
> Each item marked as **FIX** (will be fixed in migration) or **PRESERVE** (keep for parity, fix later).

---

## 🔴 Critical Security Issues

### ISS-001: X-Ray Files Publicly Accessible (CRITICAL)
- **File**: `server/server.js` line 33
- **Issue**: `app.use('/uploads', express.static(...))` serves all uploaded X-ray images without authentication. Anyone with the URL `/uploads/xrays/{filename}` can download patient X-rays.
- **SRS violation**: Week 9 specifies "access-controlled file vault"
- **Decision**: **FIX** — Serve X-ray files through an authenticated endpoint with streaming. Remove static serving.

### ISS-002: Public Registration Allows Any Role (CRITICAL)
- **File**: `server/routes/auth.js` line 20, `server/controllers/authController.js` line 32
- **Issue**: `POST /api/auth/register` is public and accepts any `role` value including `admin`. Anyone can self-register as admin.
- **SRS violation**: Week 5 RBAC matrix implies role assignment is admin-only
- **Decision**: **PRESERVE** for parity — frontend may rely on this for demo. Document as known issue. Add note for future fix (admin-only role assignment).

### ISS-003: No Rate Limiting (HIGH)
- **Files**: `server/server.js` — no rate limiter installed
- **Issue**: SRS Week 5 mentions "Express Rate Limiter (100 req/15min)" and "10 requests per minute on `/api/auth/login`" but neither is implemented. `express-rate-limit` is not in `package.json`.
- **Decision**: **FIX** — Add rate limiting to auth endpoints and global rate limit in FastAPI.

### ISS-004: Audit Logging Not Implemented (HIGH)
- **File**: `server/models/AuditLog.js` exists, `server/seeds/seed.js` line 96 is only write
- **Issue**: AuditLog model exists but no controller writes audit entries for any operation (login, CRUD, X-ray access, role changes).
- **SRS violation**: Week 5 §5 specifies audit logging for all sensitive operations
- **Decision**: **FIX** — Implement proper audit logging in FastAPI migration.

---

## 🟡 Functional Bugs

### ISS-005: Appointment Conflict Check Uses Exact Time Match Only
- **File**: `server/controllers/appointmentController.js` lines 93-98
- **Issue**: Conflict detection only checks `startTime` exact equality. A new appointment at 09:15–09:45 will NOT conflict with an existing 09:00–09:30 appointment for the same dentist, because their `startTime` values differ.
- **SRS**: Week 6 §3.1 explicitly defines the overlap formula as `Start_A < End_B AND End_A > Start_B`
- **Decision**: **FIX** — Implement proper range overlap detection in FastAPI.

### ISS-006: No Conflict Check on Appointment Update
- **File**: `server/controllers/appointmentController.js` lines 111-118
- **Issue**: `updateAppointment` uses `findByIdAndUpdate` without re-checking for time conflicts. Moving an appointment to a conflicting time/dentist will succeed silently.
- **Decision**: **FIX** — Add conflict check on update in FastAPI.

### ISS-007: Appointment Conflict Check Not Race-Safe
- **File**: `server/controllers/appointmentController.js` lines 93-104
- **Issue**: Read-then-write pattern. Two concurrent requests can both pass the `findOne` check and both create conflicting appointments.
- **Decision**: **FIX** — Use MongoDB transaction or atomic upsert pattern in FastAPI.

### ISS-008: Patient Number Generation Race Condition
- **File**: `server/models/Patient.js` lines 81-95
- **Issue**: `countDocuments` then generate number is not atomic. Two concurrent patient registrations can receive the same patient number, which would fail on the unique index but the error is not gracefully handled.
- **Decision**: **FIX** — Use atomic counter or retry-on-duplicate in FastAPI.

### ISS-009: No `end > start` Time Validation
- **File**: `server/controllers/appointmentController.js`
- **Issue**: No validation that `endTime` is after `startTime`. An appointment with `startTime: 10:00, endTime: 09:00` would be accepted.
- **Decision**: **FIX** — Add validation in FastAPI.

### ISS-010: No Tooth Number Validation
- **Files**: `server/models/Treatment.js` line 18, `server/models/XRay.js` line 26
- **Issue**: `teethNumbers` accepts any number, not just 1–32. SRS specifies "Standard tooth numbering 1–32".
- **Decision**: **FIX** — Add Pydantic validator with range 1–32.

---

## 🟡 Data Isolation Issues

### ISS-011: clinicId Not Enforced in Queries (HIGH)
- **Files**: All controllers
- **Issue**: Every model has `clinicId` field but no controller filters by it. All queries return global data regardless of clinic.
- **Decision**: **FIX** — All repository queries will be clinicId-scoped in FastAPI. For now with single clinic, this is functionally correct but architecturally broken.

### ISS-012: Patient Role Has Global Data Access
- **Files**: Patient routes — no data scoping for patient role
- **Issue**: A user with role `patient` can see all patients, all appointments, all dashboard data. SRS says patients should only "view upcoming appointments, historical care records, and itemized billing" (their own).
- **Decision**: **PRESERVE** for parity — current frontend may rely on global access. Document for future fix.

---

## 🟢 Minor Issues

### ISS-013: `UPLOAD_PATH` Env Var Unused
- **File**: `.env` line 6, `server/middleware/upload.js`
- **Issue**: `.env` defines `UPLOAD_PATH=./uploads` but the upload middleware hardcodes `path.join(__dirname, '../uploads/xrays')`.
- **Decision**: **FIX** — Use config for upload path in FastAPI.

### ISS-014: Error Handler Exposes Stack Traces in Development
- **File**: `server/middleware/errorHandler.js` line 34
- **Issue**: Stack traces included in error responses when `NODE_ENV === 'development'`. This is intentional for dev but must be ensured not to leak in production.
- **Decision**: **PRESERVE** — Same behavior in FastAPI (only in debug mode).

### ISS-015: Body Size Limit 50MB Excessive
- **File**: `server/server.js` line 29
- **Issue**: `express.json({ limit: '50mb' })` — very generous. X-ray upload limit is 10MB via Multer, so JSON body shouldn't need 50MB.
- **Decision**: **FIX** — Reduce to reasonable limit (e.g., 10MB) in FastAPI.

### ISS-016: CORS Origins Hardcoded
- **File**: `server/server.js` line 26
- **Issue**: Only `localhost:5173` and `127.0.0.1:5173` allowed. Not configurable via env.
- **Decision**: **FIX** — Make CORS origins configurable via env in FastAPI.

### ISS-017: No Request-ID Middleware
- **Issue**: No request ID generated or propagated. Makes log correlation difficult.
- **Decision**: **FIX** — Add request-ID middleware in FastAPI.

### ISS-018: X-Ray Upload Filename Sanitization Incomplete
- **File**: `server/middleware/upload.js` line 18
- **Issue**: Only replaces spaces with underscores. Other special characters (`, #, %, ...) pass through.
- **Decision**: **FIX** — Proper filename sanitization in FastAPI.

### ISS-019: No Magic Byte Validation for Uploads
- **File**: `server/middleware/upload.js` lines 23-36
- **Issue**: Only checks file extension and MIME type header. A renamed `.exe` with `image/jpeg` MIME would pass.
- **Decision**: **FIX** — Add magic byte validation in FastAPI.

---

## Incomplete Features (SRS vs Implementation)

### ISS-020: Invoice/Billing Module Not Implemented
- **SRS**: FR-07 specifies invoice generation. Week 4 ERD includes Invoice model with full schema.
- **Code**: `generateInvoiceNumber()` helper exists but no Invoice model, routes, or controllers.
- **Decision**: **PRESERVE** — Not in current code, won't add in migration. Note as future work.

### ISS-021: Prescription Module Not Implemented
- **SRS**: Mentions prescriptions as part of treatment planning.
- **Code**: Medications embedded as sub-documents in Treatment. No separate Prescription model.
- **Decision**: **PRESERVE** — Current embedded approach is sufficient. Not adding a new model.

### ISS-022: Notification System Not Implemented
- **SRS**: Mentions automated confirmation notifications.
- **Code**: Only simulated reminder in `aiController.sendAppointmentReminder()`.
- **Decision**: **PRESERVE** — Keep simulated approach.

### ISS-023: Patient Self-Service Views Not Implemented
- **SRS**: Patients should view their own appointments and history.
- **Code**: Patient role can access everything (no scoping), but there's no dedicated patient self-service UI.
- **Decision**: **PRESERVE** for parity.

---

## Summary

| Severity | Count | Fix in Migration | Preserve |
|----------|-------|------------------|----------|
| 🔴 Critical | 4 | 3 (ISS-001, ISS-003, ISS-004) | 1 (ISS-002) |
| 🟡 Functional | 8 | 7 (ISS-005 through ISS-011) | 1 (ISS-012) |
| 🟢 Minor | 7 | 6 (ISS-013 through ISS-019) | 1 (ISS-014) |
| ⬜ Incomplete | 4 | 0 | 4 (ISS-020 through ISS-023) |
| **Total** | **23** | **16** | **7** |
