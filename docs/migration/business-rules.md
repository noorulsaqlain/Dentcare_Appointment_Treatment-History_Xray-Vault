# Business Rules Audit — DentCare

> Phase A audit of all enforced business rules with source file/line references and SRS gap analysis.

---

## 1. Appointment Conflict Detection

**Rule**: No overlapping active appointments per dentist on the same date and time.

| Aspect | Detail |
|--------|--------|
| **Enforced at** | `server/controllers/appointmentController.js` lines 87–102 |
| **Logic** | Queries for existing appointment matching `{ dentist, date: same day, startTime: exact match, status: ['scheduled', 'confirmed'] }` |
| **Active statuses** | `scheduled`, `confirmed` — these block the slot |
| **Released statuses** | `cancelled`, `no-show` — excluded from conflict check |
| **SRS reference** | FR-04, Week 6 §3 |

### ⚠️ Known Gaps vs SRS

| Gap ID | Issue | Detail |
|--------|-------|--------|
| BR-1a | **Exact time match only, not range overlap** | Code checks `startTime` exact equality. If existing appt is 09:00–09:30 and new appt is 09:15–09:45, **no conflict is detected** because startTimes differ. The SRS (Week 6 §3.1) explicitly defines overlap as `Start_A < End_B AND End_A > Start_B` but the code does not implement this formula. |
| BR-1b | **Not race-safe** | Uses read-then-write pattern: `findOne()` check then `create()`. Two concurrent requests can both pass the check and both succeed. No MongoDB transaction or atomic findOneAndInsert. |
| BR-1c | **clinicId not scoped** | Conflict check does not filter by `clinicId`. Two clinics sharing a DB would incorrectly block each other's dentists. |
| BR-1d | **Only checks on create, not update** | `updateAppointment` does not re-check conflicts when changing date/time/dentist. |

---

## 2. Default Appointment Duration

**Rule**: If no `endTime` is provided, default to 30 minutes after `startTime`.

| Aspect | Detail |
|--------|--------|
| **Enforced at** | `server/controllers/appointmentController.js` lines 77–85 |
| **Logic** | Parses `startTime` as `HH:MM`, adds 30 minutes, formats back |
| **SRS reference** | Week 6 §3.3 |

### ⚠️ Known Gaps

| Gap ID | Issue | Detail |
|--------|-------|--------|
| BR-2a | **No validation of time format** | Assumes `HH:MM` format. Malformed strings silently produce `NaN`. |
| BR-2b | **No `end > start` validation** | No check that `endTime` is after `startTime`. |

---

## 3. Time Normalization

**Rule**: Accept `time` field as alias for `startTime`; default to `'09:00'` if neither provided.

| Aspect | Detail |
|--------|--------|
| **Enforced at** | `server/controllers/appointmentController.js` lines 69–74 |
| **Logic** | If no `startTime` and `time` exists → copy `time` to `startTime`. If still no `startTime` → default `'09:00'`. |

---

## 4. Dentist Auto-Assignment

**Rule**: If no dentist specified, auto-assign.

| Aspect | Detail |
|--------|--------|
| **Enforced at** | `server/controllers/appointmentController.js` lines 53–66 |
| **Logic** | If user is dentist and no dentist in body → use `req.user.id`. If still no dentist → find first active dentist. If no dentist exists → `400 { error: 'No attending dentist available or selected' }`. |
| **Also** | `server/controllers/treatmentController.js` lines 44–46 — treatment dentist auto-assigned from `req.user.id` |

---

## 5. Patient Number Auto-Generation

**Rule**: New patients auto-receive a sequential identifier `PT-YYYYMMDD-XXXX`.

| Aspect | Detail |
|--------|--------|
| **Enforced at** | `server/models/Patient.js` lines 81–95 (pre-save hook) |
| **Logic** | If new document and no `patientNumber` → count today's patients → format as `PT-{YYYYMMDD}-{counter+1 padded to 4}` |
| **SRS reference** | Week 6 §2 |

### ⚠️ Known Gaps

| Gap ID | Issue | Detail |
|--------|-------|--------|
| BR-5a | **Race condition** | `countDocuments` then save is not atomic. Two concurrent creates could generate the same number. |
| BR-5b | **Error swallowed** | catch block is empty — numbering failures are silent. |
| BR-5c | **patientNumber uniqueness** | Has `unique: true, sparse: true` index so duplicates would cause DB error, but the error is not gracefully handled. |

---

## 6. Tooth Numbering

**Rule**: Teeth are numbered 1–32 (Universal notation).

| Aspect | Detail |
|--------|--------|
| **Defined at** | `server/models/Treatment.js` line 18, `server/models/XRay.js` line 26 |
| **Enforcement** | **None** — field is `[Number]` with no min/max validation. Values outside 1–32 are accepted. |
| **SRS reference** | FR-05, Week 6 §4 |

### ⚠️ Gap

| Gap ID | Issue |
|--------|-------|
| BR-6a | No validation that tooth numbers are in range 1–32 |

---

## 7. Patient Identifier Uniqueness

**Rule**: Patient identifiers (patientNumber) must be unique.

| Aspect | Detail |
|--------|--------|
| **Enforced at** | `server/models/Patient.js` line 58 — `unique: true, sparse: true` |
| **Note** | `sparse: true` means documents without `patientNumber` are excluded from the unique constraint |

---

## 8. clinicId Data Isolation

**Rule**: All data must be isolated by `clinicId`.

| Aspect | Detail |
|--------|--------|
| **Defined on** | Patient, Appointment, Treatment, XRay, AuditLog — all default `'CLINIC-MAIN'` |
| **Enforcement** | **None** — no controller or middleware filters by `clinicId`. All queries return global data. |
| **SRS reference** | Week 5 §4 |

### ⚠️ Critical Gap

| Gap ID | Issue |
|--------|-------|
| BR-8a | `clinicId` exists on models but is never used in queries. Multi-tenancy is not enforced. |

---

## 9. Role-Based Access Control

**Rule**: Every route must be role-guarded. Deny by default.

| Aspect | Detail |
|--------|--------|
| **Enforced at** | `server/middleware/auth.js` — `protect` and `authorize` functions |
| **Coverage** | See `auth-and-rbac.md` for full matrix |

### ⚠️ Gaps

| Gap ID | Issue |
|--------|-------|
| BR-9a | Registration is public and allows any role including `admin` — no restriction |
| BR-9b | Patient role can access all patient records, not just their own |
| BR-9c | Dashboard stats show global counts — no role-based filtering |
| BR-9d | AI endpoints have no role restriction — any authenticated user can call them |

---

## 10. X-Ray File Security

**Rule**: X-rays should not be publicly accessible.

| Aspect | Detail |
|--------|--------|
| **Storage** | `server/uploads/xrays/` — files written to disk |
| **Serving** | `server.js` line 33: `app.use('/uploads', express.static(...))` — **publicly served without auth** |
| **SRS reference** | Week 9 §1 mentions "access-controlled file vault" |

### ⚠️ Critical Gap

| Gap ID | Issue |
|--------|-------|
| BR-10a | X-ray images served via static middleware — no authentication required. Anyone with the URL can access them. |
| BR-10b | No magic byte validation — only extension/MIME check |
| BR-10c | Filenames not fully sanitized (replaces spaces but not other special chars) |

---

## 11. Soft Delete for Users

**Rule**: Admin "delete" deactivates users rather than removing them.

| Aspect | Detail |
|--------|--------|
| **Enforced at** | `server/controllers/adminController.js` line 41 — `findByIdAndUpdate(..., { isActive: false })` |
| **Self-protection** | Cannot delete yourself (line 37) |
| **isActive check** | `protect` middleware checks `isActive` and returns 401 if false |

---

## 12. Self-Role-Change Prevention

**Rule**: Admin cannot change their own role.

| Aspect | Detail |
|--------|--------|
| **Enforced at** | `server/controllers/adminController.js` line 21 |
| **Logic** | If `req.user.id === req.params.id` → `400 { error: 'Cannot change your own role' }` |

---

## 13. Audit Logging

**Rule**: Sensitive operations should write audit entries.

| Aspect | Detail |
|--------|--------|
| **Model** | `server/models/AuditLog.js` |
| **Actually used** | Only in `server/seeds/seed.js` line 96 — `SYSTEM_SEED` event |
| **Not used in** | Controllers, middleware, login/logout, record CRUD |

### ⚠️ Critical Gap

| Gap ID | Issue |
|--------|-------|
| BR-13a | AuditLog model exists but is never written to from any controller. No login events, no CRUD events, no X-ray access events are logged. |

---

## 14. Invoice Generation

**Rule**: SRS FR-07 — auto-generate sequential invoice numbers `INV-YYYYMMDD-XXXX`.

| Aspect | Detail |
|--------|--------|
| **Helper exists** | `server/utils/helpers.js` → `generateInvoiceNumber()` |
| **Model** | ❌ **Not implemented** — no Invoice model |
| **SRS reference** | FR-07, Week 4 ERD |

### ⚠️ Gap

| Gap ID | Issue |
|--------|-------|
| BR-14a | Invoice/billing module is specified in SRS but not implemented. Helper function exists but is unused. |

---

## Summary: Business Rule Compliance Matrix

| Rule | SRS ID | Implemented | Correctly Enforced | Notes |
|------|--------|-------------|-------------------|-------|
| Appointment conflict detection | FR-04 | ✅ | ⚠️ Partial | Exact start-time match only, not range overlap |
| Default 30-min duration | — | ✅ | ✅ | Works correctly |
| Dentist auto-assignment | — | ✅ | ✅ | — |
| Patient number generation | — | ✅ | ⚠️ Race condition | Not atomic |
| Tooth numbering 1-32 | FR-05 | ⚠️ Field exists | ❌ No validation | Accepts any number |
| clinicId isolation | — | ⚠️ Field exists | ❌ Not enforced | Never filtered |
| RBAC on every route | — | ✅ | ⚠️ Gaps | Registration allows any role |
| X-ray access control | — | ⚠️ Upload guarded | ❌ Static serving | Files publicly accessible |
| Audit logging | — | ⚠️ Model exists | ❌ Not used | Only seed data |
| Invoice generation | FR-07 | ❌ | ❌ | Not implemented |
| Cancelled/no-show release slots | — | ✅ | ✅ | Conflict check excludes these |
| end > start validation | — | ❌ | ❌ | Not checked |
