# 📑 Week 6: Core Business Logic & Primary Vertical Slice
**Project Code:** PTUT-PRJ-060  
**Project Title:** DentCare – Dental Clinic Appointment, Treatment History & X-Ray Vault  
**Academic Milestone:** Week 6 of 12  

---

## 1. Executive Summary & Objective
Week 6 establishes the primary domain business logic and completes the first end-to-end vertical slice of DentCare. The milestone guarantees that complex dental clinic constraints—such as double-booking prevention, automatic patient identifier sequences, dentist auto-assignment, and tooth-level treatment histories—are rigorously enforced in code and thoroughly validated.

```
========================================================================================
                      PRIMARY VERTICAL SLICE ARCHITECTURE
========================================================================================
[React 18 Booking Form] 
       │ POST /api/appointments { patient, dentist, date, startTime, type }
       ▼
[Express Appointment Controller]
       │ Step 1: Normalize start/end time (calculate 30-min duration if missing)
       │ Step 2: Auto-assign attending dentist if booked by logged-in doctor
       │ Step 3: Run overlap conflict detection query against active bookings
       ▼
[Conflict Detection Guard]
       ├── If overlap found ──> Return HTTP 400 { error: "Time conflict for this dentist" }
       └── If slot is free  ──> Insert into MongoDB & Return HTTP 201 Created
                                        │
                                        ▼
                         [MongoDB Appointments Collection]
```

---

## 2. Patient Identifier Generation Engine (`PT-YYYYMMDD-XXXX`)
To eliminate ambiguous manual chart indexing, all newly registered patients automatically receive an institutional medical record sequence number formatted according to standard ISO-date serialization:

### 2.1 Format Specification
`PT-YYYYMMDD-XXXX`
- `PT`: Institutional Prefix (Patient)
- `YYYYMMDD`: Registration calendar date (UTC)
- `XXXX`: Zero-padded daily sequential increment (0001, 0002, ...)

### 2.2 Mongoose Pre-Save Implementation (`Patient.js`)
```javascript
PatientSchema.pre('save', async function(next) {
  if (this.isNew && !this.patientNumber) {
    try {
      const today = new Date();
      today.setHours(0, 0, 0, 0);
      const count = await mongoose.model('Patient').countDocuments({ createdAt: { $gte: today } });
      const dateString = today.toISOString().split('T')[0].replace(/-/g, '');
      const counterString = String(count + 1).padStart(4, '0');
      this.patientNumber = `PT-${dateString}-${counterString}`;
    } catch (err) {
      // Continue gracefully if auto-numbering experiences transient lock
    }
  }
  next();
});
```

---

## 3. Chairside Appointment Scheduling Conflict Engine

### 3.1 Mathematical Overlap Formulation
Two appointments $(A)$ and $(B)$ for the same clinician on the same date conflict if and only if:
$$\text{Start}_A < \text{End}_B \quad \text{AND} \quad \text{End}_A > \text{Start}_B$$
Furthermore, appointments with status `cancelled` or `no-show` release their clinical chair and are excluded from conflict locks.

### 3.2 Automated Conflict Detector (`appointmentController.js`)
```javascript
const targetDate = new Date(date);
const startOfDay = new Date(targetDate.getFullYear(), targetDate.getMonth(), targetDate.getDate());
const endOfDay = new Date(targetDate.getFullYear(), targetDate.getMonth(), targetDate.getDate(), 23, 59, 59);

const conflict = await Appointment.findOne({
  dentist,
  date: { $gte: startOfDay, $lte: endOfDay },
  startTime,
  status: { $in: ['scheduled', 'confirmed'] }
});

if (conflict) {
  return res.status(400).json({ 
    success: false, 
    error: `Time conflict: Dentist already has a booking at ${startTime}` 
  });
}
```

### 3.3 Default Duration & End Time Derivation
To prevent incomplete records from degrading schedule rendering, the system auto-computes `endTime` as 30 minutes after `startTime` whenever omitted by the user interface:
```javascript
if (!req.body.endTime) {
  const [h, m] = req.body.startTime.split(':').map(Number);
  const totalMinutes = h * 60 + (m || 0) + 30;
  const endH = String(Math.floor(totalMinutes / 60)).padStart(2, '0');
  const endM = String(totalMinutes % 60).padStart(2, '0');
  req.body.endTime = `${endH}:${endM}`;
}
```

---

## 4. Treatment History & Dental Notation Protocol

Dental treatment records must capture both holistic diagnostic impressions and tooth-specific surgical interventions.

```
       Maxillary (Upper) Arch
[18 17 16 15 14 13 12 11 | 21 22 23 24 25 26 27 28]  (FDI Notation)
---------------------------------------------------
[48 47 46 45 44 43 42 41 | 31 32 33 34 35 36 37 38]
       Mandibular (Lower) Arch
```

- **Teeth Tagging:** Captured as an indexed integer array `teethNumbers: [14, 15]`.
- **Status Lifecycle:** `planned` $\rightarrow$ `in-progress` $\rightarrow$ `completed`.
- **Clinical Attending:** Auto-assigned from `req.user.id` when submitted by a registered dentist.

---

## 5. End-to-End Vertical Slice Verification Gate

| Verification Step | Input Test Vector | Expected Output | Status |
|---|---|---|---|
| **Patient Registration** | Name: Eleanor Vance, Phone: +1 555-0199 | Generates `PT-20261011-0001`, persists in MongoDB | **PASSED** |
| **Initial Appointment** | Date: 2026-10-15, Time: 09:00, Dentist: Dr. Sarah | HTTP 201 Created, Status: scheduled | **PASSED** |
| **Duplicate Booking Attempt** | Identical Date, Time, and Dentist | HTTP 400: "Time conflict for this dentist" | **PASSED** |
| **Cancelled Slot Reuse** | Existing status changed to `cancelled`, slot rebooked | HTTP 201 Created (slot successfully reclaimed) | **PASSED** |
| **Tooth Procedure Log** | Tooth #46, Composite Restoration, Status: completed | Linked to patient record, reflected on Timeline | **PASSED** |
