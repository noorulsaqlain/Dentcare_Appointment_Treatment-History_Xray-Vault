# 📑 Week 2: Software Requirements Specification (IEEE 830)
**Project Code:** PTUT-PRJ-060  
**Project Title:** DentCare – Dental Clinic Appointment, Treatment History & X-Ray Vault  
**Standard:** IEEE Std 830-1998 Recommended Practice for Software Requirements Specifications  

---

## 1. Introduction

### 1.1 Purpose
This document specifies the software requirements for the **DentCare Dental Clinic Management System (PTUT-PRJ-060)**. It serves as the formal contract between academic supervisors, clinic stakeholders, and the development team.

### 1.2 Scope
DentCare is a cloud-native dental healthcare web application designed to eliminate paper dependency and fragmented messaging in independent dental practices. The system encompasses user authentication with role-based access control (RBAC), electronic patient records, scheduling with conflict prevention, clinical treatment charting, radiographic image archiving (X-Ray Vault), itemized billing, and executive analytics.

### 1.3 Definitions, Acronyms, and Abbreviations
- **RBAC:** Role-Based Access Control
- **JWT:** JSON Web Token
- **FDI / Universal:** Dental notation systems identifying human teeth (1–32)
- **CBCT:** Cone Beam Computed Tomography (3D dental imaging)
- **OPG:** Orthopantomogram (Panoramic dental X-ray)
- **HIPAA:** Health Insurance Portability and Accountability Act
- **REST:** Representational State Transfer

---

## 2. Overall Description

### 2.1 Product Perspective
DentCare operates as a modern 3-tier web application consisting of a React Single-Page Application (SPA) client, an Express.js REST API server, and a MongoDB document database.

### 2.2 User Classes and Characteristics
1. **System Administrator:** Clinic owners; configures system parameters, manages staff credentials, audits access logs.
2. **Dentist:** Licensed clinicians; diagnoses pathology, formulates treatment plans, uploads/analyzes radiographs, issues prescriptions.
3. **Receptionist:** Front-desk coordinators; handles intake, books appointments, verifies insurance/payment.
4. **Patient:** Clinic clients; views upcoming appointments, historical care records, and itemized billing.

### 2.3 Operating Environment
- **Server:** Node.js v18.x LTS or higher, Linux / Docker container runtime.
- **Client:** Modern evergreen browsers (Chrome >= 100, Firefox >= 98, Safari >= 15, Edge >= 100).
- **Database:** MongoDB Community Server 6.x or MongoDB Atlas Cloud.

---

## 3. System Use Cases & Specifications

### 3.1 System Use Case Diagram (PlantUML / Text Representation)
```
                  ┌──────────────────────────────┐
                  │       DentCare System        │
                  │                              │
[Receptionist] ──┼──> (UC-01: Register Patient) │
                 ├──> (UC-02: Book Appointment) │
                 │                               │
[Dentist] ───────┼──> (UC-03: Record Treatment)  │
                 ├──> (UC-04: Upload X-Ray)      │
                 ├──> (UC-05: AI Clinical Consult)
                 │                               │
[Administrator] ─┼──> (UC-06: Manage Staff RBAC) │
                 └──> (UC-07: Review Analytics)  │
                                                 │
[Patient] ───────┼──> (UC-08: View Oral History) │
                  └──────────────────────────────┘
```

### 3.2 Formal Use Case Specification: UC-02 Book Appointment
- **Primary Actor:** Receptionist / Dentist
- **Preconditions:** Staff is authenticated with valid JWT; patient record exists in database.
- **Main Flow:**
  1. Actor navigates to `/appointments` and triggers `Book Appointment`.
  2. Actor selects patient name, attending dentist, date, start time, and procedure type.
  3. System queries existing appointments to evaluate temporal overlap for the chosen dentist.
  4. If no conflict exists, appointment is committed to database with status `scheduled`.
  5. System triggers automated confirmation notification payload.
- **Alternative Flow (Conflict Detected):**
  - 3a. Conflict engine identifies an overlapping appointment for the dentist on the requested date/time.
  - 3b. System returns HTTP 400 with message `"Time conflict for this dentist"`.
  - 3c. Actor selects an alternate available time slot.

---

## 4. Functional Requirements

| Req ID | Module | Requirement Description | Priority |
|--------|--------|-------------------------|----------|
| **FR-01** | Auth | System shall securely authenticate users using email/password hashed with bcrypt (salt rounds >= 12). | Critical |
| **FR-02** | Auth | System shall issue cryptographically signed JWT tokens carrying user ID and RBAC roles valid for 7 days. | Critical |
| **FR-03** | Patients | System shall capture patient demographics, emergency contacts, blood group, and medical history/allergies. | High |
| **FR-04** | Appointments | System shall enforce conflict prevention to prohibit double-booking an individual dentist. | High |
| **FR-05** | Treatments | System shall link clinical procedures to specific tooth numbers (1–32) and track status (planned, in-progress, completed). | High |
| **FR-06** | X-Ray Vault | System shall store intraoral/extraoral digital radiographs up to 10MB per file with categorization and zoom lightbox. | High |
| **FR-07** | Invoices | System shall auto-generate sequential invoice numbers in format `INV-YYYYMMDD-XXXX`. | Medium |
| **FR-08** | Analytics | System shall render interactive monthly revenue trends and appointment status distribution charts. | Medium |
| **FR-09** | AI Module | System shall provide Gemini AI-assisted clinical triage analysis with local rule-based fallback. | Medium |

---

## 5. Quantifiable Non-Functional Requirements (NFRs)

### 5.1 Latency & Performance
- **NFR-01 (API Response Time):** 95% of read API endpoints (`GET /api/patients`, `GET /api/appointments`) shall respond within `<= 200 ms` under a load of 50 concurrent requests.
- **NFR-02 (Page Load Time):** First Contentful Paint (FCP) of the React SPA shall occur in `<= 1.5 seconds` on broadband connections.
- **NFR-03 (Search Latency):** Patient name/phone substring lookups shall execute in `<= 80 ms` utilizing MongoDB compound text indexes.

### 5.2 Security & Data Protection
- **NFR-04 (Transport Encryption):** All communication in transit shall strictly mandate TLS 1.3 encryption (HTTPS).
- **NFR-05 (Storage Protection):** Passwords shall never be stored in plaintext and must be salted and hashed with bcrypt; JWT secrets shall be >= 256 bits of entropy.
- **NFR-06 (Injection Protection):** All inbound payloads shall be sanitized and schema-validated to neutralize NoSQL injection and XSS vectors.

### 5.3 Availability & Reliability
- **NFR-07 (Uptime):** System availability shall meet or exceed `99.9% uptime` during operational clinic hours (08:00–20:00).
- **NFR-08 (Database Fault Tolerance):** MongoDB connection pool shall implement automated retry logic with exponential backoff on transient connection failures.
