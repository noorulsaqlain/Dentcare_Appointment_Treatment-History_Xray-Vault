# 🦷 DentCare — Dental Clinic Management System

> **PTUT-PRJ-060** | Healthcare, Telemedicine & Wellness  
> Dental Clinic Appointment, Treatment History & X-Ray Vault

![Node.js](https://img.shields.io/badge/Node.js-18+-339933?logo=node.js&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=white)
![MongoDB](https://img.shields.io/badge/MongoDB-6+-47A248?logo=mongodb&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-3-06B6D4?logo=tailwindcss&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-blue)

---

## 📋 Table of Contents

- [Problem Statement](#-problem-statement)
- [Key Features](#-key-features)
- [Tech Stack](#-tech-stack)
- [Architecture](#-architecture)
- [Project Structure](#-project-structure)
- [Getting Started](#-getting-started)
- [API Documentation](#-api-documentation)
- [User Roles](#-user-roles)
- [Screenshots](#-screenshots)
- [Database Schema](#-database-schema)
- [Security](#-security)
- [Deployment](#-deployment)
- [Contributing](#-contributing)

---

## 🔍 Problem Statement

Independent dental clinics in developing regions still rely on **physical paper files**, fragmented **WhatsApp messages**, and manual appointment books for managing patient dental records, treatment plans, and appointment scheduling. This leads to:

- **Lost patient records** and incomplete treatment histories
- **Missed appointments** due to lack of automated reminders
- **Misplaced X-ray films** with no centralized digital storage
- **No analytics** on clinic performance, revenue, or patient flow
- **Security risks** with sensitive medical data stored informally

**DentCare** solves these problems by providing a comprehensive, cloud-ready digital platform for dental clinics to manage their entire workflow.

---

## ✨ Key Features

### 🏥 Core MVP Features
1. **Patient Records Management** — Complete digital patient profiles with medical history, allergies, emergency contacts, and demographics
2. **Appointment Booking & Calendar** — Schedule, confirm, track, and manage dental appointments with conflict detection
3. **Treatment History Tracking** — Record procedures, diagnoses, medications, teeth numbers, and costs per visit
4. **X-Ray Vault** — Secure digital storage for dental radiographs (panoramic, periapical, bitewing, CBCT) with gallery view
5. **Dashboard & Analytics** — Real-time clinic statistics, revenue charts, appointment analytics, and performance metrics

### 🔐 Clinical & Platform Features
- **Multi-Role Authentication** — Admin, Dentist, Receptionist, and Patient roles with JWT-based auth
- **Admin Panel** — User directory and Role-Based Access Control (RBAC) management
- **Audit Logging** — Immutable recording of clinical and administrative operations
- **AI Clinical Assistant** — Gemini-powered dental symptom analysis and chairside triage suggestions
- **Search & Filtering** — Instant search across patient demographics and appointments
- **Responsive Design** — Clinical Teal & Porcelain modern UI adhering to Tend Dental / Aspen Dental design standards
- **Image Lightbox** — Full-screen radiographic viewing with contrast filters and diagnostic annotations

---

## 🛠 Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Frontend** | React 18 + Vite | UI framework & build tool |
| **Styling** | Tailwind CSS 3 | Utility-first CSS |
| **Routing** | React Router v6 | Client-side routing |
| **HTTP Client** | Axios | API communication |
| **Charts** | Chart.js + react-chartjs-2 | Data visualization |
| **Notifications** | react-hot-toast | Toast notifications |
| **Backend** | Node.js + Express.js | REST API server |
| **Database** | MongoDB + Mongoose | Document database & ODM |
| **Authentication** | JWT + bcryptjs | Secure auth & password hashing |
| **File Upload** | Multer | X-ray image uploads |
| **Security** | Helmet + CORS | HTTP security headers |

---

## 🏗 Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    CLIENT (React + Vite)                │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌────────┐ │
│  │Dashboard │  │Patients  │  │Appoint.  │  │X-Ray   │ │
│  │          │  │Manager   │  │Calendar  │  │Vault   │ │
│  └──────────┘  └──────────┘  └──────────┘  └────────┘ │
│  ┌──────────────────────────────────────────────────┐  │
│  │        Axios HTTP Client + Auth Context          │  │
│  └──────────────────────────────────────────────────┘  │
└───────────────────────┬─────────────────────────────────┘
                        │ REST API (JSON)
                        ▼
┌─────────────────────────────────────────────────────────┐
│                 SERVER (Express.js)                      │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌────────┐ │
│  │Auth      │  │Patient   │  │Appoint.  │  │X-Ray   │ │
│  │Routes    │  │Routes    │  │Routes    │  │Routes  │ │
│  └──────────┘  └──────────┘  └──────────┘  └────────┘ │
│  ┌──────────────────────────────────────────────────┐  │
│  │    Middleware (JWT Auth, RBAC, Error Handler)     │  │
│  └──────────────────────────────────────────────────┘  │
└───────────────────────┬─────────────────────────────────┘
                        │ Mongoose ODM
                        ▼
┌─────────────────────────────────────────────────────────┐
│              DATABASE (MongoDB)                         │
│  ┌──────┐ ┌────────┐ ┌───────────┐ ┌─────────────────┐│
│  │Users │ │Patients│ │Appointments│ │Treatments/XRays ││
│  └──────┘ └────────┘ └───────────┘ └─────────────────┘│
└─────────────────────────────────────────────────────────┘
```

---

## 📁 Project Structure

```
DentCare/
├── package.json              # Root workspace scripts
├── .gitignore               # Git ignore rules
├── README.md                # This file
│
├── server/                  # ── Backend (Express.js) ──
│   ├── package.json
│   ├── .env                 # Environment variables
│   ├── .env.example         # Env template
│   ├── server.js            # App entry point
│   ├── config/
│   │   └── db.js            # MongoDB connection
│   ├── middleware/
│   │   ├── auth.js          # JWT & RBAC middleware
│   │   ├── errorHandler.js  # Global error handler
│   │   └── upload.js        # Multer file upload config
│   ├── models/
│   │   ├── User.js
│   │   ├── Patient.js
│   │   ├── Appointment.js
│   │   ├── Treatment.js
│   │   ├── XRay.js
│   │   └── AuditLog.js
│   ├── controllers/
│   │   ├── authController.js
│   │   ├── patientController.js
│   │   ├── appointmentController.js
│   │   ├── treatmentController.js
│   │   ├── xrayController.js
│   │   ├── dashboardController.js
│   │   └── adminController.js
│   ├── routes/
│   │   ├── auth.js
│   │   ├── patients.js
│   │   ├── appointments.js
│   │   ├── treatments.js
│   │   ├── xrays.js
│   │   ├── dashboard.js
│   │   └── admin.js
│   ├── utils/
│   │   └── helpers.js
│   ├── seeds/
│   │   └── seed.js          # Database seeder
│   └── uploads/             # Uploaded X-ray images
│
├── client/                  # ── Frontend (React + Vite) ──
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   ├── postcss.config.js
│   ├── index.html
│   └── src/
│       ├── main.jsx         # App entry
│       ├── App.jsx          # Routes configuration
│       ├── index.css        # Tailwind + custom styles
│       ├── context/
│       │   └── AuthContext.jsx
│       ├── services/
│       │   └── api.js       # Axios API services
│       ├── components/
│       │   ├── layout/
│       │   │   ├── Layout.jsx
│       │   │   ├── Sidebar.jsx
│       │   │   └── Navbar.jsx
│       │   └── common/
│       │       ├── Badge.jsx
│       │       ├── DataTable.jsx
│       │       ├── DeleteConfirmModal.jsx
│       │       ├── EmptyState.jsx
│       │       ├── LoadingSpinner.jsx
│       │       ├── Modal.jsx
│       │       ├── ProtectedRoute.jsx
│       │       └── StatsCard.jsx
│       └── pages/
│           ├── Login.jsx
│           ├── Register.jsx
│           ├── Dashboard.jsx
│           ├── Patients.jsx
│           ├── PatientDetail.jsx
│           ├── Appointments.jsx
│           ├── Treatments.jsx
│           ├── XRayVault.jsx
│           ├── AdminPanel.jsx
│           ├── Profile.jsx
│           └── NotFound.jsx
```

---

## 🚀 Getting Started

### Prerequisites

- **Node.js** >= 18.x ([Download](https://nodejs.org/))
- **MongoDB** >= 6.x ([Download](https://www.mongodb.com/try/download/community)) or use [MongoDB Atlas](https://www.mongodb.com/atlas) (free tier)
- **Git** ([Download](https://git-scm.com/))

### Installation

```bash
# 1. Clone the repository
git clone <repository-url>
cd "HOD project 1"

# 2. Install all dependencies (root + server + client)
npm run install-all

# 3. Configure environment variables
# Edit server/.env with your MongoDB URI and JWT secret

# 4. Seed the database with sample data
npm run seed

# 5. Start development servers (both backend & frontend)
npm run dev
```

### Default Login Credentials (after seeding)

| Role | Email | Password |
|------|-------|----------|
| **Admin** | admin@dentcare.com | Admin@123 |
| **Dentist** | dr.smith@dentcare.com | Doctor@123 |
| **Dentist** | dr.johnson@dentcare.com | Doctor@123 |
| **Receptionist** | reception@dentcare.com | Recept@123 |

### Access URLs

| Service | URL |
|---------|-----|
| Frontend | http://localhost:5173 |
| Backend API | http://localhost:5000/api |

---

## 📡 API Documentation

### Authentication
| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| POST | `/api/auth/register` | Register new user | ❌ |
| POST | `/api/auth/login` | Login user | ❌ |
| GET | `/api/auth/me` | Get current user | ✅ |
| PUT | `/api/auth/profile` | Update profile | ✅ |

### Patients
| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| GET | `/api/patients` | List all patients | ✅ |
| POST | `/api/patients` | Create patient | ✅ |
| GET | `/api/patients/:id` | Get patient details | ✅ |
| PUT | `/api/patients/:id` | Update patient | ✅ |
| DELETE | `/api/patients/:id` | Delete patient | ✅ Admin/Dentist |
| GET | `/api/patients/:id/history` | Get patient history | ✅ |

### Appointments
| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| GET | `/api/appointments` | List appointments | ✅ |
| POST | `/api/appointments` | Book appointment | ✅ |
| GET | `/api/appointments/:id` | Get appointment | ✅ |
| PUT | `/api/appointments/:id` | Update appointment | ✅ |
| DELETE | `/api/appointments/:id` | Cancel appointment | ✅ |
| PUT | `/api/appointments/:id/status` | Update status | ✅ |

### Treatments
| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| GET | `/api/treatments` | List treatments | ✅ |
| POST | `/api/treatments` | Add treatment | ✅ |
| GET | `/api/treatments/:id` | Get treatment | ✅ |
| PUT | `/api/treatments/:id` | Update treatment | ✅ |

### X-Rays
| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| GET | `/api/xrays` | List all x-rays | ✅ |
| POST | `/api/xrays/upload` | Upload x-ray | ✅ |
| GET | `/api/xrays/:id` | Get x-ray details | ✅ |
| DELETE | `/api/xrays/:id` | Delete x-ray | ✅ |
| GET | `/api/xrays/patient/:patientId` | Patient x-rays | ✅ |

### Dashboard
| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| GET | `/api/dashboard/stats` | Clinic statistics | ✅ |
| GET | `/api/dashboard/recent-appointments` | Recent appointments | ✅ |
| GET | `/api/dashboard/revenue` | Revenue analytics | ✅ |
| GET | `/api/dashboard/appointments-by-status` | Status breakdown | ✅ |

### Admin
| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| GET | `/api/admin/users` | List all users | ✅ Admin |
| PUT | `/api/admin/users/:id/role` | Change user role | ✅ Admin |
| DELETE | `/api/admin/users/:id` | Deactivate user | ✅ Admin |
| GET | `/api/admin/user-stats` | User statistics | ✅ Admin |

---

## 👥 User Roles

| Role | Permissions |
|------|------------|
| **Admin** | Full system access, user management, RBAC, all CRUD operations |
| **Dentist** | Manage patients, appointments, treatments, x-rays, view dashboard |
| **Receptionist** | Manage patients, book appointments, view treatments & x-rays |
| **Patient** | View own appointments, treatment history, and x-rays |

---

## 🗄 Database Schema

### Entity Relationship Diagram

```
┌──────────┐     ┌───────────┐     ┌────────────┐
│  Users   │────<│ Appoint-  │>────│  Patients  │
│          │     │  ments    │     │            │
│ -name    │     │ -date     │     │ -firstName │
│ -email   │     │ -startTime│     │ -lastName  │
│ -password│     │ -endTime  │     │ -phone     │
│ -role    │     │ -type     │     │ -DOB       │
│ -phone   │     │ -status   │     │ -bloodGroup│
└──────────┘     └───────────┘     │ -allergies │
     │                │            └────────────┘
     │                │                 │    │
     ▼                ▼                 │    │
┌──────────┐     ┌───────────┐         │    │
│Treatments│────>│ AuditLogs │<────────┘    │
│          │     │           │              │
│-procedure│     │-action    │         ┌────┘
│-diagnosis│     │-entity    │         │
│-teeth[]  │     │-details   │         ▼
│-cost     │     │-actorId   │    ┌─────────┐
│-clinicId │     └───────────┘    │  X-Rays │
└──────────┘                      │         │
                                  │-imageUrl│
                                  │-type    │
                                  │-findings│
                                  └─────────┘
```

---

## 🔒 Security

- **Password Hashing** — bcrypt with salt rounds of 12
- **JWT Authentication** — Signed tokens with configurable expiration
- **Role-Based Access Control** — Middleware-enforced route permissions
- **Helmet.js** — Secure HTTP headers
- **CORS** — Configured origin restrictions
- **Input Validation** — express-validator on all endpoints
- **File Upload Security** — MIME type validation, size limits (10MB)
- **Error Sanitization** — No stack traces in production responses

---

## 🌐 Deployment

### Frontend (Vercel)
```bash
cd client
npm run build
# Deploy dist/ folder to Vercel
```

### Backend (Render)
```bash
# Set environment variables on Render:
# MONGO_URI, JWT_SECRET, JWT_EXPIRE, NODE_ENV=production
# Start command: npm start
```

### Database (MongoDB Atlas)
1. Create free cluster at [MongoDB Atlas](https://www.mongodb.com/atlas)
2. Get connection string
3. Update `MONGO_URI` in server environment

---

## 📄 License

This project is licensed under the MIT License.

---

<p align="center">
  Made with ❤️ for <strong>PTUT-PRJ-060</strong> | DentCare Dental Clinic Management System
</p>
