# DentCare Issues Audit (Phase 1)

> Audit of Bugs, Security Vulnerabilities, Dead Code, and Architecture Smells across Frontend and Backend.

---

## 1. 🔴 Critical Security Vulnerabilities

| Issue ID | Component | Description | Express Backend Status | FastAPI Migration Fix |
|---|---|---|---|---|
| **SEC-01** | X-Ray Uploads | X-ray images are stored in a public static directory (`server/uploads/xrays`) and served directly over HTTP with zero authentication. Anyone with the URL can view patient radiographs (PHI breach). | **VULNERABLE** | **FIX**: Store all files in private secure vault (`storage/vault/`) outside webroot. Serve exclusively through authenticated streaming route (`GET /api/xrays/:id/file`) verifying `clinicId` and user permissions. |
| **SEC-02** | File Upload Validation | Express `upload.js` only checked `file.mimetype` provided by client headers. Malicious executables with `.jpg` extension or spoofed headers could be uploaded. | **VULNERABLE** | **FIX**: Implement genuine file inspection via magic bytes (`filetype` or `python-magic`) to ensure real image / DICOM headers. |
| **SEC-03** | Multi-Tenant Data Leak | Mongoose models define `clinicId: 'CLINIC-MAIN'`, but controller queries (`find()`, `countDocuments()`, etc.) never filtered by `clinicId`. In a multi-clinic deployment, records would cross-contaminate. | **VULNERABLE** | **FIX**: Every repository query in FastAPI must strictly enforce `{ clinicId: current_user.clinicId }`. |
| **SEC-04** | Missing Rate Limiting | Auth endpoints (`/api/auth/login`, `/api/auth/register`) have no rate limiting in Express, leaving them vulnerable to credential stuffing / brute force attacks. | **VULNERABLE** | **FIX**: Integrate `slowapi` on auth routes (e.g. 5 attempts / minute per IP). |
| **SEC-05** | Incomplete Audit Logging | Although `AuditLog` schema exists, Express controllers never wrote to it. Sensitive operations (record edits, deletion, X-ray views, role changes) had zero audit trail. | **INCOMPLETE** | **FIX**: Implement centralized audit logging service invoked automatically on all sensitive operations. |

---

## 2. 🟠 Business Logic & Concurrency Bugs

| Issue ID | Component | Description | Express Backend Status | FastAPI Migration Fix |
|---|---|---|---|---|
| **LOGIC-01** | Appointment Scheduling | Overlap conflict check only checked `startTime === newStartTime`. If appointment A was 09:00–09:45 and appointment B was booked for 09:15–09:45, no conflict was triggered! | **BROKEN** | **FIX**: Implement proper boundary range overlap: `(newStart < existingEnd) && (newEnd > existingStart)` for all active statuses (`scheduled`, `confirmed`). |
| **LOGIC-02** | Appointment Concurrency | The check-then-insert flow in Express was non-atomic. Two simultaneous HTTP requests could both pass the conflict check and double-book a dentist. | **VULNERABLE** | **FIX**: Use MongoDB transaction or atomic reservation check. |
| **LOGIC-03** | Patient Number Race Condition | Patient numbering used `countDocuments({ createdAt: { $gte: today } }) + 1`. Two concurrent registrations on the same day could receive the same `patientNumber`. | **DEFECTIVE** | **FIX**: Use atomic sequence incrementing or timestamp-millisecond suffixes. |
| **LOGIC-04** | Tooth Number Validation | Treatment records allowed arbitrary numbers in `teethNumbers` array without boundary validation. | **UNVALIDATED** | **FIX**: Pydantic constraint `ge=1, le=32` enforcing Universal Numbering System. |
| **LOGIC-05** | Timezone Inconsistency | Date strings stored without standardized UTC normalization resulted in date shift errors across different client timezones. | **BUG** | **FIX**: Store all datetime fields in ISO 8601 UTC. |

---

## 3. 🟡 Dead Code & Architecture Smells

| Issue ID | Location | Details | Resolution |
|---|---|---|---|
| **DEAD-01** | `server/models/AuditLog.js` | Defined with indexes but never imported or called in any controller. | Wire into FastAPI audit service. |
| **DEAD-02** | `server/controllers/dashboardController.js` | Commented-out `getRevenueData` replaced by `getTreatmentTrends`. | Clean up legacy comments. |
| **DEAD-03** | `frontend/src/services/api.js` | Hardcoded `http://localhost:5000/api` instead of `import.meta.env.VITE_API_URL`. | Standardize single API client using environment configuration. |
| **DEAD-04** | Frontend components | Duplicate component definitions between `components/common/` and `components/layout/`. | Consolidate into clean Phase 2 structure. |
