# DentCare Features Status Audit (Phase 1)

> Evaluation of every system feature against working implementation, broken flows, and incomplete specifications.

---

## Feature Status Summary Table

| # | Feature Area | Status | Node.js Backend State | React Frontend State | Root Cause & Remediation Required |
|---|---|:---:|---|---|---|
| 1 | **User Auth (Login/Register)** | 🟢 Working | Implemented with bcrypt (12 rounds) & JWT | Implemented with AuthContext & ProtectedRoute | Minor: No refresh token mechanism; token stored in localStorage. |
| 2 | **User Profile Edit** | 🟡 Incomplete | Endpoint is `PUT /api/auth/profile` | Called by `Profile.jsx` | Discrepancy in fields: accepts `name, phone, avatar`, ignores specialization. |
| 3 | **Patient Directory & Search** | 🟢 Working | Text index search + pagination | `Patients.jsx` table with search bar | Needs clear loading, empty, and error feedback states. |
| 4 | **Patient Detail & History** | 🟢 Working | Returns treatments, appointments, and xrays | Tabs in `PatientDetail.jsx` | Data structure must match exact shape expected by frontend tabs. |
| 5 | **Patient Number Generation** | 🟡 Incomplete | Pre-save hook creates `PT-YYYYMMDD-XXXX` | Displayed on UI | Race condition: simple count query can duplicate if two patients created at identical millisecond. |
| 6 | **Dentist Selection Dropdown** | 🟢 Working | `GET /api/appointments/dentists` | Dropdown in appointment modal | Working. |
| 7 | **Appointment Scheduling** | 🔴 Broken | Conflict check ONLY checks exact `startTime` match | Date/time pickers in modal | **Critical Bug**: Fails to detect overlapping intervals (e.g. 09:00–09:30 overlapping with 09:15–09:45). Must implement race-safe interval overlap check: `(newStart < existingEnd) && (newEnd > existingStart)`. |
| 8 | **Appointment Status Update** | 🟢 Working | `PUT /api/appointments/:id/status` | Dropdown in table row | Slot release on cancellation must be guaranteed. |
| 9 | **Treatment Records** | 🟡 Incomplete | Basic CRUD with tooth numbers | `Treatments.jsx` form | Tooth numbers must be strictly constrained to 1–32 (Universal System). Cost calculation lacks server validation. |
| 10 | **X-Ray Vault Upload** | 🔴 Broken (Security) | Uploads via multer to static `/uploads` | File input in `XRayVault.jsx` | **Critical HIPAA/Security Gap**: Images served publicly as static assets with no auth check. Anyone with URL can download PHI. Must move to authenticated streaming or signed access outside webroot. |
| 11 | **X-Ray Lightbox & Viewing** | 🟡 Incomplete | Direct URL loading | Lightbox modal | Uses unauthenticated static paths. |
| 12 | **AI Symptom Analyzer** | 🟢 Working | Gemini REST + Fallback rule engine | Modal in `Treatments.jsx` & `PatientDetail.jsx` | Working, but needs unified error feedback and disclaimer enforcement. |
| 13 | **AI Radiographic Interpretation** | 🟡 Incomplete | `POST /api/ai/interpret-xray` | `XRayVault.jsx` | Endpoint exists with mock/rule fallback, but UI call has loose error handling. |
| 14 | **AI Appointment Reminders** | 🟡 Incomplete | `POST /api/ai/send-reminder` | Button in `Appointments.jsx` | Dispatches simulated SMS/WhatsApp payload. |
| 15 | **Dashboard Real-Time Stats** | 🟢 Working | Aggregation pipeline for counts & trends | Metric cards and charts in `Dashboard.jsx` | Working. |
| 16 | **Admin User Management** | 🟢 Working | List users, change role, deactivate | Table in `AdminPanel.jsx` | Self-deactivation properly blocked. |
| 17 | **Admin Audit Logging** | 🔴 Incomplete (Dead Code) | `AuditLog` model defined with indexes | No UI page; controllers NEVER wrote to `auditlogs` | **Critical Gap**: Controllers never recorded any mutations, logins, or views. Must integrate automatic audit logging across all sensitive operations. |
| 18 | **Multi-Tenant Isolation** | 🔴 Broken (Security) | Schema has `clinicId: 'CLINIC-MAIN'` | Not passed in headers | **Critical Multi-Tenancy Defect**: Query filters in Express controllers never included `clinicId`. Users from Clinic A could theoretically see records from Clinic B if DB was shared. |
