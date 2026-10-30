# 📑 Week 3: High-Level Architecture & Cloud Topology
**Project Code:** PTUT-PRJ-060  
**Project Title:** DentCare – Dental Clinic Appointment, Treatment History & X-Ray Vault  
**Academic Milestone:** Week 3 of 12  

---

## 1. 3-Tier System Architecture

```
========================================================================================
                                TIER 1: PRESENTATION LAYER
                     (Client: React 18, Vite, Tailwind CSS, Chart.js)
========================================================================================
   [Dentist Browser]          [Receptionist Desktop]         [Admin Dashboard]
          │                             │                            │
          └─────────────────────────────┼────────────────────────────┘
                                        │ HTTPS / TLS 1.3
                                        │ JSON Payloads + Bearer JWT
                                        ▼
========================================================================================
                              TIER 2: APPLICATION / API LAYER
                   (Server: Node.js 18 LTS, Express.js REST Framework)
========================================================================================
   ┌─────────────────────────────────────────────────────────────────────────────────┐
   │ Security & Middleware Pipeline: Helmet, CORS, Morgan, JWT Auth, Multer, Rate-Limit │
   └─────────────────────────────────────────────────────────────────────────────────┘
                                        │
     ┌──────────────────┬───────────────┴───────────────┬──────────────────┐
     ▼                  ▼                               ▼                  ▼
[Auth Service]   [Patient & Clinical]          [X-Ray Vault & Media]  [AI Decision Engine]
• JWT Sign/Verify • Scheduling Engine          • Multer Storage Pipe  • Gemini 1.5 Flash
• Bcrypt Salt 12  • Treatment Record Engine    • Static File Server   • Rule Fallback
• RBAC Guards     • Financial Billing Engine   • Image Lightbox Pipe  • SMS Notification
                                        │
                                        │ Mongoose ODM Driver (TCP / TLS)
                                        ▼
========================================================================================
                                 TIER 3: DATA PERSISTENCE LAYER
                             (Database: MongoDB Document Store)
========================================================================================
   ┌─────────────────┬──────────────────┬─────────────────┬────────────────────────┐
   │  users (Auth)   │ patients (EHR)   │ appointments    │ treatments / invoices  │
   │  Compound Index │ Text Index       │ Compound Index  │ Aggregation Pipelines  │
   └─────────────────┴──────────────────┴─────────────────┴────────────────────────┘
```

---

## 2. Data Flow Diagrams (DFD)

### 2.1 DFD Level 0 (Context Level Diagram)
```
  [Clinic Staff / Dentist / Receptionist]
          │
          │ 1. Credentials, Patient Records, Appointments, Radiographs
          ▼
   ┌────────────────────────────────────────────────────────┐
   │                                                        │
   │            0.0 DentCare Dental Clinic System           │
   │                                                        │
   └────────────────────────────────────────────────────────┘
          ▲
          │ 2. Patient Histories, Analytical Reports, Radiographs, AI Advice
          │
      [Patient]
```

### 2.2 DFD Level 1 (Decomposition Diagram)
```
                        ┌───────────────────────────────┐
  [Staff/Dentist] ─────>│ 1.0 Authentication & RBAC    │──────> [D1: Users Store]
                        └──────────────┬────────────────┘
                                       │ Validated JWT
                                       ▼
                        ┌───────────────────────────────┐
  [Patient Intake] ────>│ 2.0 Patient & Clinical EHR    │<=====> [D2: Patients Store]
                        └──────────────┬────────────────┘
                                       │ Patient ID
                                       ▼
                        ┌───────────────────────────────┐
  [Booking Form] ──────>│ 3.0 Conflict-Free Scheduling  │<=====> [D3: Appointments Store]
                        └──────────────┬────────────────┘
                                       │ Session Context
                                       ▼
                        ┌───────────────────────────────┐
  [Radiograph Upload] ─>│ 4.0 X-Ray Vault & Media Pipe  │<=====> [D4: X-Ray Records & Disk]
                        └──────────────┬────────────────┘
                                       │
                                       ▼
                        ┌───────────────────────────────┐
  [Billing & Analytics] │ 5.0 Financial Engine & Reports│<=====> [D5: Invoices Store]
                        └───────────────────────────────┘
```

---

## 3. System Boundaries
- **Inside System Boundary:**
  - Secure credential storage and session state.
  - Clinical records, treatment charting, and tooth diagrams.
  - Digital radiograph processing, storage, and retrieval.
  - Conflict-free calendar and schedule management.
  - Aggregation engine for clinic revenue and operational throughput.
- **Outside System Boundary (External Services):**
  - Upstream Google Gemini Generative AI endpoints.
  - SMS gateway carrier / WhatsApp notification relays.
  - Physical dental imaging hardware (sensors, OPG machines).

---

## 4. Cloud Infrastructure Stack Justification (Zero-Cost Tier)

| Component | Selected Cloud Provider | Architecture Justification | Zero-Cost Feasibility |
|-----------|-------------------------|----------------------------|------------------------|
| **Frontend SPA** | **Vercel** | Global Edge CDN distribution, instant atomic deployments from Git, automatic SSL certificate provisioning, zero build latency with Vite. | 100% Free on Hobby Tier (100GB bandwidth/month). |
| **Backend API** | **Render** | Native Node.js runtime, zero-configuration Docker support, environment variable encryption, integrated continuous deployment from GitHub main branch. | 100% Free on Web Service Tier with automated health checks. |
| **Database** | **MongoDB Atlas** | Managed M0 multi-cloud cluster, automated daily snapshots, native horizontal scalability, built-in vector and text search, TLS-encrypted connections. | 100% Free on M0 Cluster (512MB storage, shared RAM, forever free). |
| **Object Storage** | **Local Disk / Cloudinary Free** | Direct filesystem serving via Express static assets with Helmet CORS override for prototype, easily mapped to Cloudinary for production. | Free tier supports 25GB managed digital radiographs. |
| **AI Inference** | **Google AI Studio (Gemini API)** | Low-latency clinical text summarization with Gemini 1.5 Flash; generous free rate limit (15 requests/minute). | Free with API key; local clinical rule engine serves as 100% offline fallback. |
