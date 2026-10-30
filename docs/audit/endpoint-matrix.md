# DentCare Endpoint Matrix (Phase 1 Audit)

> Source of Truth: Existing Express Backend (`server/routes/`, `server/controllers/`) & React Frontend Callers (`src/services/api.js`, pages, context).

---

## Summary of All 26 Endpoints

| Group | Method | Path | Auth Required | Roles Permitted | Controller Function | Frontend Service Caller | Frontend UI Consumers |
|---|---|---|---|---|---|---|---|
| **Auth** | POST | `/api/auth/register` | ❌ None (Public) | Any | `authController.register` | `authService.register` | `Register.jsx`, `AuthContext.jsx` |
| **Auth** | POST | `/api/auth/login` | ❌ None (Public) | Any | `authController.login` | `authService.login` | `Login.jsx`, `AuthContext.jsx` |
| **Auth** | GET | `/api/auth/me` | ✅ Bearer JWT | Any authenticated | `authController.getMe` | `authService.getProfile` | `AuthContext.jsx`, `Navbar.jsx`, `Layout.jsx` |
| **Auth** | PUT | `/api/auth/profile` | ✅ Bearer JWT | Any authenticated | `authController.updateProfile` | `authService.updateProfile` | `Profile.jsx` |
| **Patients** | GET | `/api/patients` | ✅ Bearer JWT | Any authenticated | `patientController.getPatients` | `patientService.getAll` | `Patients.jsx`, `Appointments.jsx` |
| **Patients** | POST | `/api/patients` | ✅ Bearer JWT | Any authenticated | `patientController.createPatient` | `patientService.create` | `Patients.jsx` (New Patient Modal) |
| **Patients** | GET | `/api/patients/:id` | ✅ Bearer JWT | Any authenticated | `patientController.getPatient` | `patientService.getById` | `PatientDetail.jsx` |
| **Patients** | PUT | `/api/patients/:id` | ✅ Bearer JWT | Any authenticated | `patientController.updatePatient` | `patientService.update` | `PatientDetail.jsx` |
| **Patients** | DELETE | `/api/patients/:id` | ✅ Bearer JWT | `admin`, `dentist` | `patientController.deletePatient` | `patientService.delete` | `Patients.jsx`, `PatientDetail.jsx` |
| **Patients** | GET | `/api/patients/:id/history` | ✅ Bearer JWT | Any authenticated | `patientController.getPatientHistory` | `patientService.getHistory` | `PatientDetail.jsx` (Treatments/X-rays/Appointments tab) |
| **Appointments** | GET | `/api/appointments/dentists` | ✅ Bearer JWT | Any authenticated | `appointmentController.getDentists` | `appointmentService.getDentists` | `Appointments.jsx` (Dentist selection dropdown) |
| **Appointments** | GET | `/api/appointments` | ✅ Bearer JWT | Any authenticated | `appointmentController.getAppointments` | `appointmentService.getAll` | `Appointments.jsx`, `Dashboard.jsx` |
| **Appointments** | POST | `/api/appointments` | ✅ Bearer JWT | `admin`, `dentist`, `receptionist` | `appointmentController.createAppointment` | `appointmentService.create` | `Appointments.jsx` (New Appointment Modal) |
| **Appointments** | GET | `/api/appointments/:id` | ✅ Bearer JWT | Any authenticated | `appointmentController.getAppointment` | `appointmentService.getById` | `Appointments.jsx` |
| **Appointments** | PUT | `/api/appointments/:id` | ✅ Bearer JWT | `admin`, `dentist`, `receptionist` | `appointmentController.updateAppointment` | `appointmentService.update` | `Appointments.jsx` |
| **Appointments** | DELETE | `/api/appointments/:id` | ✅ Bearer JWT | `admin`, `dentist` | `appointmentController.deleteAppointment` | `appointmentService.delete` | `Appointments.jsx` |
| **Appointments** | PUT | `/api/appointments/:id/status` | ✅ Bearer JWT | `admin`, `dentist`, `receptionist` | `appointmentController.updateAppointmentStatus` | `appointmentService.updateStatus` | `Appointments.jsx` (Status badge dropdown) |
| **Treatments** | GET | `/api/treatments` | ✅ Bearer JWT | `admin`, `dentist` | `treatmentController.getTreatments` | `treatmentService.getAll` | `Treatments.jsx` |
| **Treatments** | POST | `/api/treatments` | ✅ Bearer JWT | `admin`, `dentist` | `treatmentController.createTreatment` | `treatmentService.create` | `Treatments.jsx` (New Treatment Modal) |
| **Treatments** | GET | `/api/treatments/:id` | ✅ Bearer JWT | `admin`, `dentist` | `treatmentController.getTreatment` | `treatmentService.getById` | `Treatments.jsx` |
| **Treatments** | PUT | `/api/treatments/:id` | ✅ Bearer JWT | `admin`, `dentist` | `treatmentController.updateTreatment` | `treatmentService.update` | `Treatments.jsx` |
| **XRays** | GET | `/api/xrays` | ✅ Bearer JWT | `admin`, `dentist` | `xrayController.getXRays` | `xrayService.getAll` | `XRayVault.jsx` |
| **XRays** | POST | `/api/xrays/upload` | ✅ Bearer JWT | `admin`, `dentist` | `xrayController.uploadXRay` | `xrayService.upload` | `XRayVault.jsx` (Upload X-Ray Modal) |
| **XRays** | GET | `/api/xrays/:id` | ✅ Bearer JWT | `admin`, `dentist` | `xrayController.getXRay` | `xrayService.getById` | `XRayVault.jsx` (Lightbox/Viewer) |
| **XRays** | DELETE | `/api/xrays/:id` | ✅ Bearer JWT | `admin`, `dentist` | `xrayController.deleteXRay` | `xrayService.delete` | `XRayVault.jsx` |
| **XRays** | GET | `/api/xrays/patient/:patientId` | ✅ Bearer JWT | `admin`, `dentist` | `xrayController.getPatientXRays` | `xrayService.getByPatient` | `PatientDetail.jsx` |
| **Dashboard** | GET | `/api/dashboard/stats` | ✅ Bearer JWT | Any authenticated | `dashboardController.getStats` | `dashboardService.getStats` | `Dashboard.jsx` (Summary Metrics) |
| **Dashboard** | GET | `/api/dashboard/recent-appointments` | ✅ Bearer JWT | Any authenticated | `dashboardController.getRecentAppointments` | `dashboardService.getRecentAppointments` | `Dashboard.jsx` (Recent List Table) |
| **Dashboard** | GET | `/api/dashboard/treatment-trends` | ✅ Bearer JWT | Any authenticated | `dashboardController.getTreatmentTrends` | `dashboardService.getTreatmentTrends` | `Dashboard.jsx` (Monthly Trend Bar/Line Chart) |
| **Dashboard** | GET | `/api/dashboard/appointments-by-status` | ✅ Bearer JWT | Any authenticated | `dashboardController.getAppointmentsByStatus` | `dashboardService.getAppointmentsByStatus` | `Dashboard.jsx` (Status Distribution Pie/Donut) |
| **Admin** | GET | `/api/admin/users` | ✅ Bearer JWT | `admin` | `adminController.getUsers` | `adminService.getUsers` | `AdminPanel.jsx` (Staff/User Management Table) |
| **Admin** | PUT | `/api/admin/users/:id/role` | ✅ Bearer JWT | `admin` | `adminController.updateUserRole` | `adminService.updateUserRole` | `AdminPanel.jsx` (Role Selector) |
| **Admin** | DELETE | `/api/admin/users/:id` | ✅ Bearer JWT | `admin` | `adminController.deleteUser` | `adminService.deleteUser` | `AdminPanel.jsx` (Deactivate/Delete User) |
| **Admin** | GET | `/api/admin/user-stats` | ✅ Bearer JWT | `admin` | `adminController.getUserStats` | `adminService.getUserStats` | `AdminPanel.jsx` (Role Breakdown Cards) |
| **AI** | POST | `/api/ai/analyze-symptoms` | ✅ Bearer JWT | Any authenticated | `aiController.analyzeSymptoms` | `aiService.analyzeSymptoms` | `Treatments.jsx`, `PatientDetail.jsx` |
| **AI** | POST | `/api/ai/interpret-xray` | ✅ Bearer JWT | Any authenticated | `aiController.interpretXRay` | `aiService.interpretXRay` | `XRayVault.jsx` |
| **AI** | POST | `/api/ai/send-reminder` | ✅ Bearer JWT | Any authenticated | `aiController.sendAppointmentReminder` | `aiService.sendReminder` | `Appointments.jsx` |

---

## Detailed Payload & Response Specifications

### 1. Auth (`/api/auth`)
- `POST /register`:
  - Body: `{ name: str, email: str, password: str (>=6), role?: 'admin'|'dentist'|'receptionist'|'patient', phone?: str, specialization?: str }`
  - Response (201): `{ success: true, token: str, user: { id: str, name: str, email: str, role: str, avatar: str } }`
  - Errors: 400 `{ success: false, errors: [...] }` or `{ success: false, error: 'User already exists' }`
- `POST /login`:
  - Body: `{ email: str, password: str }`
  - Response (200): `{ success: true, token: str, user: { id: str, name: str, email: str, role: str, avatar: str } }`
  - Errors: 401 `{ success: false, error: 'Invalid credentials' }`
- `GET /me`:
  - Headers: `Authorization: Bearer <token>`
  - Response (200): `{ success: true, data: UserObject }`
- `PUT /profile`:
  - Body: `{ name?: str, phone?: str, avatar?: str }`
  - Response (200): `{ success: true, data: UserObject }`

### 2. Patients (`/api/patients`)
- `GET /`: Query: `page`, `limit`, `search` -> `{ success: true, count: int, pagination: { page, limit, totalPages, total }, data: [Patient] }`
- `POST /`: Body: `{ firstName: str, lastName: str, email?: str, phone: str, dateOfBirth?: str, gender?: str, address?: {...}, bloodGroup?: str, allergies?: [...], medicalHistory?: str, emergencyContact?: {...} }` -> Response (201): `{ success: true, data: Patient }`
- `GET /:id`: Response (200): `{ success: true, data: { ...Patient, stats: { treatments, appointments, xrays } } }`
- `GET /:id/history`: Response (200): `{ success: true, data: { treatments: [...], appointments: [...], xrays: [...] } }`

### 3. Appointments (`/api/appointments`)
- `GET /dentists`: Response (200): `{ success: true, count: int, data: [{ _id, name, email, specialization, phone }] }`
- `GET /`: Query: `startDate`, `endDate`, `status`, `dentist`, `patient` -> Response (200): `{ success: true, count: int, data: [Appointment] }`
- `POST /`: Body: `{ patient: ObjectId, dentist?: ObjectId, date: Date, startTime: str (HH:mm), endTime?: str (HH:mm), type: str, notes?: str }`
  - Response (201): `{ success: true, data: Appointment }`
  - Conflict Error: 400 `{ success: false, error: 'Time conflict for this dentist at ...' }`
- `PUT /:id/status`: Body: `{ status: 'scheduled'|'confirmed'|'in-progress'|'completed'|'cancelled'|'no-show' }` -> Response (200): `{ success: true, data: Appointment }`

### 4. Treatments (`/api/treatments`)
- `GET /`: Query: `patient`, `dentist`, `status`, `page`, `limit` -> `{ success: true, count: int, pagination: {...}, data: [Treatment] }`
- `POST /`: Body: `{ patient: ObjectId, appointment?: ObjectId, dentist?: ObjectId, teethNumbers: [int], procedure: str, description?: str, diagnosis?: str, medications: [...], cost: num, status: 'planned'|'in-progress'|'completed', notes?: str }` -> Response (201): `{ success: true, data: Treatment }`

### 5. XRays (`/api/xrays`)
- `POST /upload`: Multipart form-data (`file`, `patient`: ObjectId, `type`: str, `teethNumbers`: JSON str/array, `notes`: str, `findings`: str) -> Response (201): `{ success: true, data: XRay }`
- `GET /patient/:patientId`: Response (200): `{ success: true, count: int, data: [XRay] }`

### 6. Dashboard (`/api/dashboard`)
- `GET /stats`: `{ success: true, data: { totalPatients, totalAppointmentsToday, upcomingAppointmentsCount, totalDentists, totalTreatments, completedTreatments, totalXRays } }`
- `GET /recent-appointments`: `{ success: true, data: [Appointment] }`
- `GET /treatment-trends`: `{ success: true, data: [{ _id: { year, month }, count, completed }] }`
- `GET /appointments-by-status`: `{ success: true, data: [{ _id, count }] }`

### 7. Admin (`/api/admin`)
- `GET /users`: `{ success: true, count: int, pagination: {...}, data: [User] }`
- `PUT /users/:id/role`: Body: `{ role: str }` -> `{ success: true, data: User }`
- `DELETE /users/:id`: Soft delete (`isActive: false`) -> `{ success: true, data: User }`
- `GET /user-stats`: `{ success: true, data: [{ _id: role, count }] }`

### 8. AI (`/api/ai`)
- `POST /analyze-symptoms`: Body: `{ symptoms: str, patientAge?: str/num, medicalHistory?: str, teethNumbers?: str }` -> `{ success: true, source: str, data: { differentialDiagnosis: [...], recommendedProcedures: [...], suggestedMedications: [...], patientPostCareInstructions: [...], urgencyLevel: str } }`
- `POST /interpret-xray`: Body: `{ xrayType?: str, teethNumbers?: str, clinicalNotes?: str }` -> `{ success: true, data: { xrayType, teethEvaluated, suggestedFindings, clinicalRecommendations, radiologicalQualityScore, disclaimer } }`
- `POST /send-reminder`: Body: `{ patientName, phone, appointmentDate, appointmentTime, doctorName, channel?: 'sms'|'whatsapp' }` -> `{ success: true, data: { messageId, recipient, channel, status: 'DELIVERED', dispatchedAt, content } }`
