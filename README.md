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
- **Multi-Role Authentication** — Patients sign in through Clerk. Three fixed staff identities use password sign-in and short-lived, HTTP-only sessions.
- **Admin Panel** — User directory and account status management. Staff identities and roles are configured through the backend environment.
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
| **Authentication** | Clerk + PyJWT + bcrypt | Clerk JWKS verification for patients and HS256 staff sessions stored in HTTP-only cookies |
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
│   │   │   ├── clerk.py      # Clerk JWKS and session-token verification
│   │   │   └── security.py   # Secret masking and safe string comparison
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
│   ├── .env.example          # Frontend Clerk/API environment template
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
- A Clerk application with matching frontend publishable and backend issuer/JWKS settings (patients)

### Quick Start (Monorepo)

Configure both environment files and start MongoDB first, then run this from the project root:

```bash
# 1. Start both backend and frontend concurrently
npm run dev
```

### Manual Component Setup

Create `backend/.env` from `backend/.env.example` and `frontend/.env` from `frontend/.env.example` if those files do not already exist. Set patient Clerk values for the same application, `MONGODB_URI`, and `DATABASE_NAME`. In `backend/.env`, also set a random `STAFF_JWT_SECRET` and three distinct staff emails, names, and passwords. Each password must be at least 16 characters. Keep those values only in the ignored backend environment file or your deployment secret store.

#### MongoDB Atlas DNS troubleshooting (Windows)

If the API log reports an SRV/TXT lookup failure, copy only the cluster hostname from `MONGODB_URI` (the part after `mongodb+srv://` and before the next `/`; do not include or share the username or password), then check both Atlas DNS records in PowerShell:

```powershell
$atlasHost = "cluster0.example.mongodb.net"
Resolve-DnsName -Name "_mongodb._tcp.$atlasHost" -Type SRV
Resolve-DnsName -Name $atlasHost -Type TXT
```

Replace the example hostname with the hostname from your Atlas URI. If SRV/TXT lookups fail but normal host lookups work, the DNS resolver may not support SRV records. You can compare the SRV lookup against Google DNS:

```powershell
Resolve-DnsName -Server 8.8.8.8 -Name "_mongodb._tcp.$atlasHost" -Type SRV
```

If the API error says `getaddrinfo failed` for a replica-set node, test that node hostname separately:

```powershell
$nodeHost = "replica-node.example.mongodb.net"
Resolve-DnsName -Name $nodeHost -Type A
Test-NetConnection -ComputerName $nodeHost -Port 27017
```

Replace the example with the node hostname shown in the error. A failed DNS lookup points to the system DNS/network. If DNS resolves but the TCP test fails, check outbound firewall access to port `27017` and the client IP in Atlas Network Access. The standard `mongodb://` URI is a workaround for SRV lookup failures only; it still needs the individual node hostnames to resolve. If the hostnames do not resolve, verify the Atlas hostname and cluster status, then contact the network/ISP DNS provider if the resolver remains intermittent.

The staff roles are administrator, receptionist, and dentist. Passwords are bcrypt-hashed before storage in MongoDB. To create or rotate the three accounts from the backend directory, run `python -m app.scripts.seed`. The API also applies the configured accounts when it initializes its database connection. The dentist profile fields are configurable through the `STAFF_DOCTOR_*` environment variables; the initial profile uses Dr. Ayesha Khan, BDS, FCPS (Orthodontics), 12 years of experience, a PKR consultation fee, weekly timings, a short bio, and a local photo placeholder.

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

After creating and configuring `backend/.env` and `frontend/.env`, run `docker compose up --build`. The stack connects the API to Atlas using `MONGODB_URI`, then serves the frontend with `/api` requests proxied to the backend. The Docker build excludes local environment files. The API initializes the three configured staff accounts and does not seed demo patients or appointments.

### Production Deployment

Deploy the repository **from its root** to Vercel; the root `vercel.json` builds the `frontend` and `backend` services and routes `/api/*` to FastAPI. Use MongoDB Atlas for persistent data. In Vercel Project Settings → Environment Variables, configure the backend service with `MONGODB_URI`, `DATABASE_NAME`, `STAFF_JWT_SECRET`, and the staff account email, name, and password variables listed in `backend/.env.example`. Add `CLERK_ISSUER`, `CLERK_JWKS_URL`, and `CLERK_SECRET_KEY` for the same Clerk application used by the frontend. Set the frontend service's `VITE_CLERK_PUBLISHABLE_KEY` to the matching Clerk publishable key. Keep Vercel system environment variables enabled: the backend reads the production domain from `VERCEL_PROJECT_PRODUCTION_URL`, uses it for Clerk's allowed party and CORS origin, and stores X-Ray files in MongoDB instead of ephemeral function disk. If system environment variables are disabled, set backend `APP_ENV=production` and `CORS_ORIGINS` to a JSON array containing the exact deployed origin, for example `["https://your-project.vercel.app"]`. Leave `VITE_API_URL` unset (or set it to `/api`) so the browser uses Vercel's same-origin backend route. Never put backend secrets in frontend variables. After changing variables, redeploy the latest production commit.

To confirm the deployment, open `https://your-project.vercel.app/api/health`; it should report a healthy database. Then sign in once with a staff account and once with a patient Clerk account. If patient authentication returns 401, confirm Vercel system environment variables are enabled and that the deployed domain is allowed in the Clerk dashboard; the backend derives its `azp` allowlist from the production frontend origin. If a request reports a database error, check the Atlas URI, database user permissions, and Atlas network access list in Vercel's backend runtime logs.

---

### Role Assignment

Patients authenticate through Clerk; the `users` collection in Atlas controls their DentCare role, and new patient accounts receive patient access. Staff authenticate through the single backend using the three credentials in its environment configuration. Password hashes are stored in `users_staff`; matching clinic profiles use the same IDs in `users`. Selecting a role on the login screen never grants permissions. Staff invitations and role changes are disabled in the Admin workspace; update backend configuration and run the seed command to change staff identities or roles.

The optional demo seeder is restricted to non-production databases whose `DATABASE_NAME` ends in `_demo` or `_test`; do not point it at the live clinic database.

---

## 📡 API Endpoints

### Authentication (`/api/auth`)
| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| POST | `/api/auth/staff/login` | Verify configured staff credentials and set the HTTP-only session cookie | Public, rate-limited |
| GET | `/api/auth/me` | Resolve staff cookie or patient Clerk profile | Staff cookie / Clerk session |
| POST | `/api/auth/sync` | Compatibility endpoint for the current signed-in profile | Staff cookie / Clerk session |
| POST | `/api/auth/logout` | Clear the staff session cookie | Public |
| PUT | `/api/auth/profile` | Update profile information | Staff cookie / Clerk session |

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
| POST | `/api/xrays/{id}/access-url` | Issue a private file URL that expires in five minutes | Record owner / authorized staff |
| GET | `/api/xrays/signed/{id}?token=...` | Stream a radiograph using its short-lived signed URL | Signed URL |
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
| PUT | `/api/admin/users/{id}/role` | Disabled; roles are managed through environment configuration | Admin (410) |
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

- **Patient Authentication**: Clerk manages patient sign-in and issues session tokens. The API verifies signature, expiry, issuer, and authorized-party claim using Clerk's JWKS.
- **Staff Authentication**: The API verifies environment-seeded bcrypt hashes, applies five login attempts per minute per IP, and issues one-hour HS256 JWTs in HTTP-only cookies. Production cookies use `Secure` and `SameSite=None`; staff cookie requests also require an allowed origin and DentCare request header.
- **CORS and Request Limits**: Development accepts the local Vite origins. Production requires one exact HTTPS frontend origin in `CORS_ORIGINS`. API bodies are capped at 2 MiB; X-ray multipart requests are capped at the configured file limit (maximum 10 MiB) plus 1 MiB for multipart data.
- **Rate Limits**: Staff sign-in allows five attempts per minute per IP. X-ray uploads allow ten requests per minute per IP.
- **Role-Based Access Control**: DentCare loads the authoritative role from its user record; the role selected on the login screen never grants permissions.
- **Patient Record Isolation**: Clerk subject IDs map directly to patient records and patient reads are constrained to that mapping.
- **Appointment Collision Protection**: Unique doctor/time indexes and per-minute slot keys prevent concurrent overlapping bookings.
- **Upload Validation**: X-rays require an allowed extension, MIME type, matching file signature, random storage name, and the configured size limit.
- **Private File Access**: Radiographs are stored outside public static paths and can be streamed through authenticated routes or five-minute signed URLs.
- **Consistent API Errors**: API errors include a readable `detail` and stable `code` while retaining the existing `error` field for clients.
- **Paginated Lists**: Patient, appointment, dentist, treatment, invoice, audit, and X-ray list APIs support bounded pagination and their available filters.
- **Security Headers**: Responses include `X-Content-Type-Options`, `X-Frame-Options`, `X-XSS-Protection`, `Referrer-Policy`, and `Strict-Transport-Security`.

## 🗃 Database Schema

The API initializes indexes for `users_staff`, `patients`, `appointments`, `treatments`, `xrays`, `services`, `notifications`, and `audit_logs` when MongoDB connects. Patient records have a unique partial `clerkUserId` index and a phone lookup index. Active appointment records use unique doctor/time and per-minute slot indexes to prevent duplicate and overlapping bookings. Pydantic v2 schemas validate request data and the service, notification, audit, pagination, error, and X-ray upload contracts.

X-ray file uploads use a 10 MB maximum (or the lower `MAX_UPLOAD_SIZE_BYTES` value), random server-generated names, private vault storage, and short-lived signed download URLs. Set `CLINIC_TIMEZONE` to the clinic's IANA timezone; the default is `Asia/Karachi`. Keep `CORS_ORIGINS` set to exactly the public frontend origin in production (for example, `https://your-clinic.example`); the API rejects wildcard, insecure, or multi-origin production CORS settings at startup.

Frontend staff login, patient, and appointment forms use Zod schemas aligned with their backend Pydantic limits. Public landing-page copy and doctor/service details are maintained in `frontend/src/config/siteContent.ts`.

---

## 📄 License

This project is licensed under the MIT License.
