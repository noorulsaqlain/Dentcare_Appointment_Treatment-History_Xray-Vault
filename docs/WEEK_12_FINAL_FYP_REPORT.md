# Week 12 — Final FYP Report

**Title** DentCare — Dental Clinic Appointment, Treatment History & X-Ray Vault  
**Project code** PTUT-PRJ-060  
**Milestone** Final Viva  
**Repository** [DentCare on GitHub](https://github.com/noorulsaqlain/Dentcare_Appointment_Treatment-History_Xray-Vault)

## Abstract

DentCare is a web-based dental clinic management application designed to organize patient records, appointment scheduling, treatment histories and radiographic images. The system combines a React interface, a FastAPI backend and MongoDB storage. It includes staff administration, clinic dashboards and patient-facing AI-assisted symptom triage and X-ray review. The AI tools provide educational support and require clinical review. This report describes the implemented system, its verification approach and the limitations that remain before wider deployment.

## 1. Introduction

Dental clinics need to connect appointments with patient histories, treatments and radiographs. Paper records and separate communication tools can make this information difficult to retrieve. DentCare aims to provide a consistent digital workspace for clinic staff and patients.

### 1.1 Objectives

- Maintain searchable patient profiles and treatment histories.
- Schedule appointments and identify conflicting bookings.
- Store and retrieve dental radiographs with associated metadata.
- Provide billing records, clinic dashboards and administrative views.
- Offer cautious AI-assisted symptom triage and image review.

### 1.2 Scope

The application supports clinic administration, reception, dentist and patient workflows. It is an academic prototype. It has not been established as a clinically validated diagnostic system.

## 2. Requirements and design

The main entities include users, patients, appointments, treatments, radiographs, invoices and notifications. Patient and appointment workflows link records across the clinic. The interface provides role-appropriate navigation and forms. The system uses a three-tier design with a browser client, an application API and a document database.

## 3. Implementation

| Layer | Technology |
|---|---|
| Presentation | React, Vite, Tailwind CSS, React Router and Chart.js |
| Application | Python, FastAPI and Pydantic |
| Data | MongoDB with asynchronous PyMongo |
| External services | Clerk for patient identity and Gemini for AI-assisted workflows |
| Delivery | Render Blueprint and GitHub Actions configuration |

The backend exposes REST endpoints for records, appointments, treatments, radiographs, invoices, notifications and dashboards. The frontend uses an API service layer to load and update data.

## 4. Functional modules

### 4.1 Patient and appointment management

Patient profiles hold clinic information and connect to appointments and treatment histories. Booking checks for overlapping appointments. Staff can review and update relevant appointment information.

### 4.2 Treatment history and X-ray Vault

Treatment records retain clinical information and tooth references. The vault links radiographic images to patients and displays associated metadata. Viewing an image does not replace a dentist’s interpretation.

### 4.3 Billing and administration

Invoices represent clinic billing records. Administrative views provide account information and clinic summaries. Dashboard charts depend on the available data.

### 4.4 AI support

The patient AI workspace provides Symptom Triage and X-ray Review. Gemini can generate supportive output when configured and available. Symptom analysis may use labelled basic guidance when live AI is unavailable. Outputs can be incomplete or incorrect and require review by a qualified dentist.

## 5. Verification

The repository contains pytest suites for core workflows and a frontend build process. CI is configured to measure the selected domain coverage against a 70% threshold. The actual coverage, test results and deployment outcome should be recorded from the submitted commit’s workflow run. Use synthetic records for the live demonstration.

## 6. Deployment

The repository includes a Render Blueprint and CI configuration. MongoDB connectivity and external identity and AI settings are required for their respective features. A public deployment is confirmed only after the owner configures hosting and verifies the public URLs and health response.

## 7. Limitations and future work

- AI output requires clinical validation and dentist review.
- External SMS, maps and payment processing require additional provider integration.
- Availability depends on database, network and provider service limits.
- Future work may include DICOM viewing, richer reminders and a formal usability study.

## 8. Conclusion

DentCare demonstrates how a modular web application can connect common dental clinic workflows. The project provides a foundation for further evaluation and improvement. Production use with real patient data would require additional institutional review and validation.

## References

- Project source and implementation documentation in the repository linked above.
- FastAPI documentation — https://fastapi.tiangolo.com/
- React documentation — https://react.dev/
- MongoDB documentation — https://www.mongodb.com/docs/
- Gemini API documentation — https://ai.google.dev/
- Clerk documentation — https://clerk.com/docs

