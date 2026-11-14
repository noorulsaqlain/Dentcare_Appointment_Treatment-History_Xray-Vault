# 🦷 DentCare — Dental Clinic Management System

> **PTUT-PRJ-060** | Healthcare, Telemedicine & Wellness  
> Dental Clinic Appointment, Treatment History & X-Ray Vault

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)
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
- [Database Schema](#-database-schema)
- [Security](#-security)
- [Deployment](#-deployment)
- [License](#-license)

---

## 🔍 Problem Statement

Independent dental clinics often rely on **physical paper files**, fragmented **messaging apps**, and manual appointment books for managing patient dental records, treatment plans, and appointment scheduling. This leads to:

- **Lost patient records** and incomplete treatment histories
- **Missed appointments** due to lack of automated reminders
- **Misplaced X-ray films** with no centralized digital storage
- **No analytics** on clinic performance, revenue, or patient flow
- **Security risks** with sensitive medical data stored informally

**DentCare** solves these problems by providing a modern, cloud-ready digital platform for dental clinics to manage their entire workflow.

---

## ✨ Key Features

### 🏥 Core MVP Features
1. **Patient Records Management** — Complete digital patient profiles with medical history, allergies, emergency contacts, and demographics.
2. **Appointment Booking & Calendar** — Schedule, confirm, track, and manage dental appointments with double-booking collision prevention.
3. **Treatment History Tracking** — Record procedures, diagnoses, medications, teeth numbers (1–32 ISO standard), and costs per visit.
4. **X-Ray Vault** — Secure digital storage for dental radiographs (panoramic, periapical, bitewing, CBCT) with magic-byte file verification and authenticated streaming.
5. **Dashboard & Analytics** — Real-time clinic statistics, revenue charts, appointment analytics, and performance metrics.

### 🔐 Clinical & Platform Features
- **Multi-Role Authentication** — Admin, Dentist, Receptionist, and Patient roles with JWT-based auth and bcrypt (12 rounds).
- **Admin Panel** — User directory and Role-Based Access Control (RBAC) management.
- **Audit Logging** — Immutable recording of clinical and administrative operations.
- **AI Clinical Assistant** — Gemini-powered dental symptom analysis, triage suggestions, and radiograph interpretative assistance.
- **Search & Filtering** — Instant search across patient demographics and appointments.

---

## 🛠 Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Frontend** | React 18 + Vite | Modern Single Page Application (SPA) |
| **Styling** | Tailwind CSS 3 | Utility-first clinical responsive design |
| **Routing** | React Router v6 | Client-side routing & protected routes |
| **HTTP Client** | Axios | Configured API communication & interceptors |
| **Charts** | Chart.js + react-chartjs-2 | Clinic performance & trend visualization |
| **Notifications** | react-hot-toast | Toast notifications |
| **Backend** | Python 3.11+ / FastAPI | High-performance asynchronous REST API |
| **Validation** | Pydantic v2 | Strict schema validation & serialization |
| **Database** | MongoDB + Async PyMongo | Non-blocking document database |
| **Authentication** | PyJWT + bcrypt | Secure tokens & 12-round password hashing |
| **Vault & Files** | Filetype + Python-Multipart | Magic-byte MIME verification & streaming |
| **Documentation** | Swagger / OpenAPI | Interactive API docs at `/docs` |

---

## 🏗 Architecture

```
┌─────────────────────────────────────────────────────────┐
│                   FRONTEND (React 18 + Vite)            │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌────────┐  │
│  │Dashboard │  │Patients  │  │Appoint.  │  │X-Ray   │  │
│  │          │  │Manager   │  │Calendar  │  │Vault   │  │
│  └──────────┘  └──────────┘  └──────────┘  └────────┘  │
│  ┌──────────────────────────────────────────────────┐   │
│  │        Axios HTTP Client + Auth Context          │   │
│  └──────────────────────────────────────────────────┘   │
└───────────────────────┬─────────────────────────────────┘
                        │ REST API (JSON)
                        ▼
┌─────────────────────────────────────────────────────────┐
│                  BACKEND (Python FastAPI)               │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌────────┐  │
│  │Auth      │  │Patient   │  │Appoint.  │  │X-Ray   │  │
│  │Routes    │  │Routes    │  │Routes    │  │Routes  │  │
│  └──────────┘  └──────────┘  └──────────┘  └────────┘  │
│  ┌──────────────────────────────────────────────────┐   │
│  │  ASGI Middleware (CORS, SecurityHeaders, RequestId)│   │
│  └──────────────────────────────────────────────────┘   │
└───────────────────────┬─────────────────────────────────┘
                        │ Async PyMongo Client
                        ▼
┌─────────────────────────────────────────────────────────┐
│                  DATABASE (MongoDB)                     │
│  ┌──────┐ ┌────────┐ ┌───────────┐ ┌─────────────────┐ │
│  │Users │ │Patients│ │Appointments│ │Treatments/XRays │ │
│  └──────┘ └────────┘ └───────────┘ └─────────────────┘ │
└─────────────────────────────────────────────────────────┘
```

---

## 📁 Project Structure

```
DentCare/
├── backend/                  # ── FastAPI Backend ──
│   ├── app/
│   │   ├── api/
│   │   │   ├── deps.py       # Authentication & DB dependencies
│   │   │   └── routes/       # Endpoint routers (auth, patients, appointments, etc.)
│   │   ├── core/
│   │   │   ├── config.py     # Pydantic v2 application settings
│   │   │   └── security.py   # JWT & bcrypt security utilities
│   │   ├── database/
│   │   │   ├── connection.py # Async PyMongo client & index setups
│   │   │   └── seed.py       # Database seeder script
│   │   ├── middleware/       # ASGI security headers & error normalization
│   │   ├── models/           # Domain models
│   │   ├── schemas/          # Pydantic request/response schemas
│   │   └── services/         # Clinical business logic & external integrations
│   ├── tests/                # Automated pytest suite
│   ├── .env.example          # Backend environment template
│   ├── Dockerfile            # Container configuration
│   └── requirements.txt      # Pinned Python dependencies
│
├── frontend/                 # ── React + Vite Frontend ──
│   ├── src/
│   │   ├── components/       # UI components (Layout, Navbar, Sidebar, Modals)
│   │   ├── context/          # React AuthContext
│   │   ├── pages/            # Dashboard, Patients, Appointments, X-Rays, Admin
│   │   └── services/         # Axios API service layer
│   ├── index.html            # Single page entry point
│   ├── package.json          # Frontend dependencies
│   ├── tailwind.config.js    # Tailwind styling configuration
│   ├── vite.config.js        # Vite bundler configuration
│   └── Dockerfile            # Frontend container configuration
│
├── docs/                     # Project architectural documentation & contracts
├── docker-compose.yml        # Full-stack Docker orchestration
├── package.json              # Monorepo root scripts
└── README.md                 # Project documentation
```

---

## 🚀 Getting Started

### Prerequisites

- **Python** >= 3.11 ([Download](https://python.org/))
- **Node.js** >= 18.x ([Download](https://nodejs.org/))
- **MongoDB** >= 6.x (Local service or [MongoDB Atlas](https://www.mongodb.com/atlas))
- A Clerk application with matching frontend publishable and backend issuer/JWKS settings

### Quick Start (Monorepo)

Configure the Clerk environment files and start MongoDB first, then run this from the project root:

```bash
# 1. Start both backend and frontend concurrently
npm run dev
```

### Manual Component Setup

Create `backend/.env` from `backend/.env.example` and `frontend/.env` from `frontend/.env.example` if those files do not already exist. Set the Clerk values for the same Clerk application in both files, and set `MONGODB_URI` plus `DATABASE_NAME` for Atlas.

#### 1. Backend Setup (FastAPI)
```bash
cd backend

# Create virtual environment and install requirements
python -m venv .venv
# Windows:
.\.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

pip install -r requirements.txt

# Run backend development server
uvicorn app.main:app --reload --port 8000
```
Backend will be live at: `http://localhost:8000`  
Interactive OpenAPI Docs: `http://localhost:8000/docs`

#### 2. Frontend Setup (React + Vite)
```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```
Frontend will be live at: `http://localhost:5173`

### Docker Setup

After creating and configuring `backend/.env` and `frontend/.env`, run `docker compose up --build`. The stack connects the API to Atlas using `MONGODB_URI`, then serves the frontend with `/api` requests proxied to the backend. It does not seed or overwrite clinic data.

---

### Role Assignment

Clerk authenticates the account; the `users` collection in Atlas controls its DentCare role. A new unassigned account receives patient access. To bootstrap the first administrator, sign in once, then use Atlas to set that user's `role` to `administrator` and assign the correct `clinicId`. After that, manage staff roles from the Admin workspace. Selecting a role on the login screen never grants permissions.

The optional demo seeder is restricted to non-production databases whose `DATABASE_NAME` ends in `_demo` or `_test`; do not point it at the live clinic database.

---

## 📡 API Endpoints

### Authentication (`/api/auth`)
| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| POST | `/api/auth/register` | Register new user account | Public |
| POST | `/api/auth/login` | Login and obtain JWT token | Public |
| GET | `/api/auth/me` | Retrieve authenticated user profile | Required |
| PUT | `/api/auth/profile` | Update profile information | Required |
| PUT | `/api/auth/updatepassword` | Change user password | Required |

### Patients (`/api/patients`)
| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| GET | `/api/patients` | List patients with pagination & search | Required |
| POST | `/api/patients` | Register new patient record | Required |
| GET | `/api/patients/{id}` | Get complete patient record | Required |
| PUT | `/api/patients/{id}` | Update patient details | Required |
| DELETE | `/api/patients/{id}` | Soft-delete patient record | Admin / Dentist |
| GET | `/api/patients/{id}/history` | Retrieve full clinical history | Required |

### Appointments (`/api/appointments`)
| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| GET | `/api/appointments` | List appointments (filterable by date/status) | Required |
| GET | `/api/appointments/dentists` | List active dentists for scheduling | Required |
| POST | `/api/appointments` | Book appointment (collision-checked) | Required |
| GET | `/api/appointments/{id}` | Get appointment details | Required |
| PUT | `/api/appointments/{id}` | Reschedule/update appointment | Required |
| PUT | `/api/appointments/{id}/status` | Update appointment status | Required |
| DELETE | `/api/appointments/{id}` | Cancel appointment | Required |

### Treatments (`/api/treatments`)
| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| GET | `/api/treatments` | List treatments | Required |
| POST | `/api/treatments` | Record new treatment procedure | Dentist / Admin |
| GET | `/api/treatments/{id}` | Get treatment details | Required |
| PUT | `/api/treatments/{id}` | Update treatment record | Dentist / Admin |
| GET | `/api/treatments/patient/{patient_id}` | Patient treatment timeline | Required |

### X-Ray Vault (`/api/xrays`)
| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| GET | `/api/xrays` | List stored radiographs | Required |
| POST | `/api/xrays/upload` | Upload X-ray (magic-byte validated) | Required |
| GET | `/api/xrays/{id}` | Get radiograph metadata | Required |
| GET | `/api/xrays/{id}/file` | Authenticated radiograph streaming | Required |
| DELETE | `/api/xrays/{id}` | Delete radiograph record | Admin / Dentist |

### Dashboard & Analytics (`/api/dashboard`)
| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| GET | `/api/dashboard/stats` | Clinic KPI metrics & counters | Required |
| GET | `/api/dashboard/recent-appointments` | Recent upcoming appointments | Required |
| GET | `/api/dashboard/treatment-trends` | Monthly treatment trends | Required |
| GET | `/api/dashboard/appointments-by-status` | Appointment status distribution | Required |

### Administration (`/api/admin`)
| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| GET | `/api/admin/users` | List staff & user accounts | Admin |
| PUT | `/api/admin/users/{id}/role` | Modify user role permissions | Admin |
| DELETE | `/api/admin/users/{id}` | Deactivate user account | Admin |
| GET | `/api/admin/user-stats` | System user demographic metrics | Admin |

### Clinical AI Assistant (`/api/ai`)
| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| POST | `/api/ai/analyze-symptoms` | Dental symptom triage & suggestions | Required |
| POST | `/api/ai/interpret-xray` | AI-assisted radiograph interpretation | Required |
| POST | `/api/ai/send-reminder` | Automated reminder dispatch | Required |

---

## 🔒 Security & Compliance

- **Bcrypt (12 Rounds)**: All passwords hashed with industry-standard cost factor.
- **JWT Authentication**: HS256 signed stateless bearer tokens.
- **Role-Based Access Control**: Strict role enforcement across `admin`, `dentist`, `receptionist`.
- **Magic-Byte MIME Verification**: File uploads verified using `filetype` byte signatures (prevents executable file injection).
- **Protected File Streaming**: Radiographs are not exposed via open static directories; served through authenticated streaming routes.
- **Security Headers**: Standard OWASP headers injected on all HTTP responses (X-Content-Type-Options, X-Frame-Options, CSP).

---

## 📄 License

This project is licensed under the MIT License.
