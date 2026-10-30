# 📋 Week 1: Problem Discovery & User Personas
**Project Code:** PTUT-PRJ-060  
**Project Title:** DentCare – Dental Clinic Appointment, Treatment History & X-Ray Vault  
**Academic Milestone:** Week 1 of 12  
**Date Claimed:** October 4, 2026  

---

## 1. Problem Statement
Independent private dental clinics frequently experience acute operational friction resulting from their dependence on unstandardized physical paper charts, scattered WhatsApp chat logs, and unindexed local computer storage. This administrative fragmentation causes frequent record misplacement, uncoordinated follow-up treatments, delayed retrieval of dental radiographs during clinical procedures, and appointment no-show rates reaching 20–30%, directly degrading patient oral health outcomes and clinic profitability.

---

## 2. Target User Interviews & Operational Friction Analysis

### 2.1 Interview 1: General Dental Practitioner
- **Participant:** Dr. Sarah Jenkins, Lead Dentist (Private Practice, 8 years experience)
- **Observed Pain Points:**
  - Finding a patient's historical X-ray film or previous composite shade during an ongoing dental chair session consumes 5–10 minutes of staff time.
  - WhatsApp messages sent by patients for booking get buried under personal chats.
  - Multi-stage treatments (such as Root Canal Therapy across 3 visits) lack centralized progress tracking and end up documented on loose paper slips.

### 2.2 Interview 2: Clinic Front-Desk Receptionist
- **Participant:** Marcus Wright, Head Receptionist (Solo clinic, 40 patients/day)
- **Observed Pain Points:**
  - Overlapping double-bookings due to manual diary entry errors.
  - Patients forgetting appointment times because manual phone calls are time-consuming.
  - Inability to quickly check unpaid invoices or generate itemized treatment receipts.

---

## 3. User Personas

### Persona 1: Clinical User (The Attending Dentist)
- **Name:** Dr. Tariq Al-Mansoor, BDS, DDS
- **Role:** Primary Dental Surgeon
- **Demographics:** Age 39, runs a private dental clinic with 2 dental operatories.
- **Goals:**
  - Rapidly pull up high-resolution periapical and panoramic X-rays chairside.
  - Record precise teeth numbers (FDI / Universal numbering system) and diagnosed caries or periodontal status.
  - Formulate structured multi-visit treatment plans with transparent pricing.
- **Frustrations:**
  - Misplaced physical patient files resulting in repeated diagnostic X-rays and patient radiation exposure.
  - Lack of a centralized vault to compare pre-operative and post-operative radiographs.
- **Tech Affinity:** High smartphone comfort; uses iPad chairside.

### Persona 2: Administrative User (The Receptionist)
- **Name:** Elena Rostova
- **Role:** Front-Desk Administrator & Billing Coordinator
- **Demographics:** Age 28, manages patient reception, phone inquiries, and daily cash flow.
- **Goals:**
  - Book, reschedule, and verify appointment slots in seconds without double-booking dentists.
  - Register new patient demographic data, medical histories, and drug allergies.
  - Send automated appointment reminder alerts to reduce clinic no-shows.
- **Frustrations:**
  - Patient complaints about long check-in wait times due to paper form filling.
  - Manual tallying of day-end cash receipts and uncollected patient fees.
- **Tech Affinity:** Proficient in web browsers and basic spreadsheet software.

---

## 4. Five Core MVP Features Defined

1. **Digital Patient Registry & Longitudinal Dental Record:**
   Centralized demographic capture, drug allergies, medical risk history, and complete appointment/treatment timeline.
2. **Conflict-Free Appointment Scheduling Engine:**
   Interactive calendar with real-time dentist availability checks, status state transitions (Scheduled, Confirmed, Completed, Cancelled), and automated reminder triggers.
3. **Structured Dental Treatment Tracker:**
   Tooth-specific (Teeth #1–32) procedure logging, multi-item prescription formulation, status tracking, and procedure cost itemization.
4. **Secure Digital X-Ray Vault:**
   Categorized cloud repository for intraoral and extraoral radiographs (Panoramic, Periapical, Bitewing, CBCT) with zoom lightbox and chronological comparison.
5. **Real-Time Clinic Analytics & Billing Dashboard:**
   Executive metrics reporting active patients, daily schedule occupancy, monthly revenue charts, and payment settlement statuses.
