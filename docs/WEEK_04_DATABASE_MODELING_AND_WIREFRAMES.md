# 📑 Week 4: Database Modeling & UI Wireframes
**Project Code:** PTUT-PRJ-060  
**Project Title:** DentCare – Dental Clinic Appointment, Treatment History & X-Ray Vault  
**Academic Milestone:** Week 4 of 12  

---

## 1. Database Entity-Relationship Diagram (ERD)

```
┌─────────────────────────┐             ┌─────────────────────────┐
│          User           │ 1         * │       Appointment       │
├─────────────────────────┤─────────────├─────────────────────────┤
│ _id: ObjectId [PK]      │             │ _id: ObjectId [PK]      │
│ name: String            │             │ patient: ObjectId [FK]  │──────┐
│ email: String [UNIQUE]  │             │ dentist: ObjectId [FK]  │      │
│ password: String (hash) │             │ date: Date              │      │
│ role: Enum              │             │ startTime: String       │      │
│ phone: String           │             │ endTime: String         │      │
│ specialization: String  │             │ type: Enum              │      │
│ avatar: String          │             │ status: Enum            │      │
│ isActive: Boolean       │             │ notes: String           │      │
│ createdAt: Date         │             │ createdBy: ObjectId[FK] │      │
└─────────────────────────┘             └─────────────────────────┘      │
             │ 1                                                         │
             │                                                           │
             │ *                                                         │
┌─────────────────────────┐                                              │
│        Treatment        │                                              │
├─────────────────────────┤                                              │
│ _id: ObjectId [PK]      │                                              │
│ patient: ObjectId [FK]  │<─────────────────────────────────────────────┤
│ appointment: ObjId [FK] │                                              │
│ dentist: ObjectId [FK]  │                                              │
│ teethNumbers: [Number]  │                                              │
│ procedure: String       │                                              │
│ diagnosis: String       │                                              │
│ medications: [SubDoc]   │                                              │
│ cost: Number            │                                              │
│ status: Enum            │                                              │
│ notes: String           │                                              │
└─────────────────────────┘                                              │
             │ *                                                         │
             │                                                           │
             │ 1                                                         ▼
┌─────────────────────────┐             ┌─────────────────────────┐
│         Invoice         │             │         Patient         │
├─────────────────────────┤ *         1 ├─────────────────────────┤
│ _id: ObjectId [PK]      │─────────────┤ _id: ObjectId [PK]      │
│ invoiceNumber: String   │             │ firstName: String       │
│ patient: ObjectId [FK]  │             │ lastName: String        │
│ treatments: [ObjId]     │             │ email: String           │
│ items: [SubDoc]         │             │ phone: String           │
│ subtotal: Number        │             │ dateOfBirth: Date       │
│ tax: Number             │             │ gender: Enum            │
│ discount: Number        │             │ address: Object         │
│ totalAmount: Number     │             │ bloodGroup: Enum        │
│ paidAmount: Number      │             │ allergies: [String]     │
│ status: Enum            │             │ medicalHistory: String  │
│ paymentMethod: Enum     │             │ emergencyContact: Object│
│ dueDate: Date           │             │ registeredBy: ObjectId  │
└─────────────────────────┘             └─────────────────────────┘
                                                     │ 1
                                                     │
                                                     │ *
                                        ┌─────────────────────────┐
                                        │          XRay           │
                                        ├─────────────────────────┤
                                        │ _id: ObjectId [PK]      │
                                        │ patient: ObjectId [FK]  │
                                        │ uploadedBy: ObjectId    │
                                        │ imageUrl: String        │
                                        │ originalName: String    │
                                        │ type: Enum              │
                                        │ teethNumbers: [Number]  │
                                        │ notes: String           │
                                        │ findings: String        │
                                        │ takenDate: Date         │
                                        └─────────────────────────┘
```

---

## 2. MongoDB Indexing Definitions & Justifications

| Collection | Index Specification | Index Type | Engineering Rationale |
|------------|---------------------|------------|-----------------------|
| `users` | `{ email: 1 }` | Unique Ascending | Prevents duplicate user accounts and guarantees `O(1)` credential lookup at authentication. |
| `patients` | `{ firstName: 1, lastName: 1 }` | Compound Ascending | Accelerates patient alphabetical roster rendering and name sorting. |
| `patients` | `{ firstName: "text", lastName: "text", phone: "text", email: "text" }` | Compound Full-Text | Powers fast substring search queries across all patient records in `<= 50ms`. |
| `appointments` | `{ dentist: 1, date: 1 }` | Compound Ascending | Essential for real-time calendar queries and the appointment conflict detection engine. |
| `appointments` | `{ patient: 1, status: 1 }` | Compound Index | Optimizes retrieval of a patient's historical and upcoming visit timeline. |
| `treatments` | `{ patient: 1, dentist: 1 }` | Compound Index | Speeds up patient electronic dental records and dentist productivity reporting. |
| `xrays` | `{ patient: 1, takenDate: -1 }` | Compound Index | Ensures chronological rendering of radiographs in the X-Ray Vault gallery. |
| `invoices` | `{ invoiceNumber: 1 }` | Unique Ascending | Enforces strict accounting uniqueness for financial invoice sequences. |

---

## 3. Complete REST API Endpoint Contracts

```
Authentication:
POST   /api/auth/register       -> Body: { name, email, password, role, phone } => { success, token, user }
POST   /api/auth/login          -> Body: { email, password } => { success, token, user }
GET    /api/auth/me             -> Headers: Bearer <JWT> => { success, data: user }
PUT    /api/auth/profile        -> Headers: Bearer <JWT> => { success, data: updatedUser }

Patients:
GET    /api/patients            -> Query: ?page=1&limit=10&search=John => { count, totalPages, data: [] }
POST   /api/patients            -> Body: { firstName, lastName, phone, bloodGroup... } => { success, data }
GET    /api/patients/:id        -> Response: { success, data: Patient, stats: { treatments, appts, xrays } }
PUT    /api/patients/:id        -> Body: { ...updatedFields } => { success, data }
DELETE /api/patients/:id        -> Headers: Admin/Dentist => { success: true }
GET    /api/patients/:id/history -> Aggregated timeline of treatments, appointments, xrays

Appointments:
GET    /api/appointments        -> Query: ?startDate=&endDate=&status=&dentist= => { success, count, data }
POST   /api/appointments        -> Body: { patient, dentist, date, startTime, type } => { success, data }
GET    /api/appointments/:id    -> Response: { success, data: PopulatedAppointment }
PUT    /api/appointments/:id    -> Body: { ...fields } => { success, data }
PUT    /api/appointments/:id/status -> Body: { status: 'confirmed' | 'completed' } => { success, data }
DELETE /api/appointments/:id    -> Response: { success: true }

Treatments:
GET    /api/treatments          -> Query: ?patient=&dentist=&status= => { success, data }
POST   /api/treatments          -> Body: { patient, procedure, teethNumbers, cost } => { success, data }
GET    /api/treatments/:id      -> Response: { success, data }
PUT    /api/treatments/:id      -> Body: { ...fields } => { success, data }

X-Ray Vault:
GET    /api/xrays               -> Query: ?patient=&type= => { success, data: [] }
POST   /api/xrays/upload        -> Multipart form-data with file + { patient, type, notes } => { success, data }
GET    /api/xrays/:id           -> Response: { success, data: XRay }
DELETE /api/xrays/:id           -> Unlinks image file from disk and deletes DB document
GET    /api/xrays/patient/:id   -> All radiographs for specified patient

AI Decision Support & Communications:
POST   /api/ai/analyze-symptoms -> Body: { symptoms, teethNumbers, patientAge } => { differentialDiagnosis, ... }
POST   /api/ai/interpret-xray   -> Body: { xrayType, teethNumbers } => { suggestedFindings, recommendations }
POST   /api/ai/send-reminder    -> Body: { phone, appointmentDate, doctorName } => { messageId, status }

Executive Analytics & Administration:
GET    /api/dashboard/stats     -> Total patients, today's visits, monthly revenue, active treatments
GET    /api/dashboard/revenue   -> Monthly aggregated billings for the past 6 months
GET    /api/dashboard/appointments-by-status -> Breakdown of visit states for doughnut chart
GET    /api/admin/users         -> RBAC user directory
PUT    /api/admin/users/:id/role -> Body: { role: 'admin' | 'dentist' | 'receptionist' }
GET    /api/admin/user-stats    -> Count breakdown by role
```

---

## 4. UI Wireframes (Primary Screens)

### Wireframe 1: Executive Dashboard (`/dashboard`)
```
+------------------------------------------------------------------------------------+
| [DentCare 🦷]   Search...                   [Notifications 🔔]  [Dr. Tariq (Dentist) 👤]|
+--------------+---------------------------------------------------------------------+
| Dashboard    |  Welcome back, Dr. Tariq!  [Wed, Oct 14, 2026]  [🤖 AI Clinical Assistant]
| Patients     +--------------------+--------------------+--------------------+--------+
| Appointments | Total Patients     | Today's Appts      | Monthly Revenue    | Active |
| Treatments   | 1,248 (+12%)       | 18                 | $14,250 (+8%)      | 34     |
| X-Ray Vault  +--------------------+--------------------+--------------------+--------+
| Admin Panel  | [Revenue Bar Chart (6 Months)]          | [Status Doughnut Chart]     |
|              +-----------------------------------------+-----------------------------+
|              | Recent Appointments                     | Quick Actions               |
|              | • Sarah Connor - 09:30 AM - Root Canal  | [+ New Patient]             |
|              | • John Miller  - 10:15 AM - Cleaning    | [+ Book Appointment]        |
|              | • Alex Vance   - 11:00 AM - Extraction  | [+ AI Clinical Triage]      |
+--------------+-----------------------------------------+-----------------------------+
```

### Wireframe 2: Digital X-Ray Vault (`/xray-vault`)
```
+------------------------------------------------------------------------------------+
| DentCare 🦷  | X-Ray Vault Gallery            [Filter: All Types ▼]  [+ Upload Radiograph]|
+--------------+---------------------------------------------------------------------+
| Dashboard    | [Search Patient or Tooth...]                    [Grid View ⊞] [List ☰]|
| Patients     +---------------------------------------------------------------------+
| Appointments | +------------------+  +------------------+  +------------------+     |
| Treatments   | | [OPG Panoramic]  |  | [Periapical PA]  |  | [Bitewing BW]    |     |
| X-Ray Vault* | | John Smith (34)  |  | Sarah Jenkins(28)|  | Marcus Lee (45)  |     |
| Admin        | | Tooth #18-#31    |  | Tooth #14        |  | Quadrant 1 & 4   |     |
|              | | Date: Oct 02     |  | Date: Oct 04     |  | Date: Oct 08     |     |
|              | | [Zoom] [Delete]  |  | [Zoom] [Delete]  |  | [Zoom] [Delete]  |     |
|              | +------------------+  +------------------+  +------------------+     |
+--------------+---------------------------------------------------------------------+
```

### Wireframe 3: Patient Longitudinal Record (`/patients/:id`)
```
+------------------------------------------------------------------------------------+
| DentCare 🦷  | < Back to Patients                                   [Edit Patient ✏️] |
+--------------+---------------------------------------------------------------------+
| Dashboard    | [Avatar] John Doe (Age 34) | Blood: O+ | Phone: +1 555-0192                 |
| Patients*    | Allergies: Penicillin, Latex | Med History: Controlled Hypertension        |
| Appointments +---------------------------------------------------------------------+
| Treatments   | [Tab: Treatment History]   [Tab: Appointments]   [Tab: Radiographs]   |
| X-Ray Vault  +---------------------------------------------------------------------+
| Admin        | Date       Tooth #  Procedure                  Dentist      Cost    Status  |
|              | 2026-10-01 #14      Composite Restoration     Dr. Tariq    $150    Done    |
|              | 2026-09-15 #30      Endodontic Therapy (RC)   Dr. Smith    $650    Done    |
|              | 2026-09-02 Full     Ultrasonic Scaling        Dr. Tariq    $90     Done    |
+--------------+---------------------------------------------------------------------+
```

### Wireframe 4: Conflict-Free Appointment Calendar (`/appointments`)
```
+------------------------------------------------------------------------------------+
| DentCare 🦷  | Appointments Calendar                 [Date Picker 📅]  [+ Book Slot]|
+--------------+---------------------------------------------------------------------+
| Filter by: [Status: All ▼] [Dentist: Dr. Tariq ▼]               [Week ▦] [List ☰]     |
|              +-----------+-----------+-----------+-----------+-----------+---------+
| 09:00 - 09:30| [John D.] |           | [Mary K.] |           | [Sam T.]  |         |
| 09:30 - 10:00| [John D.] | [Alex B.] | [Mary K.] | [Paul R.] |           |         |
| 10:00 - 10:30|           | [Alex B.] |           | [Paul R.] | [Eva W.]  |         |
| 10:30 - 11:00| [Conflict-Protected Block - Dentist Busy]     |           |         |
+--------------+---------------------------------------------------------------------+
```
