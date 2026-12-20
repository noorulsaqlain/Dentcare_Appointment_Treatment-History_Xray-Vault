# Week 7 — Midterm Progress Report and Live Prototype

**Project** DentCare — Dental Clinic Appointment, Treatment History & X-Ray Vault  
**Project code** PTUT-PRJ-060  
**Milestone** Midterm evaluation, Week 7  
**Repository** [DentCare on GitHub](https://github.com/noorulsaqlain/Dentcare_Appointment_Treatment-History_Xray-Vault)

## 1. Project overview

DentCare is a web application for managing dental clinic workflows. It brings patient profiles, appointments, treatment records, radiographs and billing into one workspace. Staff and patients use separate sign-in flows and see features relevant to their roles.

## 2. Prototype architecture

The React and Vite frontend communicates with a Python FastAPI REST API. Pydantic models validate request data. Async PyMongo connects the API to MongoDB. Patient sign-in uses Clerk, while configured staff accounts use the application’s staff session flow. The API also provides an OpenAPI interface at /docs.

## 3. Demonstration plan

| Step | Demonstration | Expected evidence |
|---|---|---|
| 1 | Open the application and sign in with a configured staff account | The appropriate workspace opens |
| 2 | Register a synthetic patient and locate the record | Saved profile appears in the patient list |
| 3 | Book an appointment with an available dentist | Appointment appears in the schedule |
| 4 | Try an overlapping booking for the same dentist | The application reports the conflict |
| 5 | Record a treatment and open the patient history | The new treatment appears in the timeline |
| 6 | Upload an approved sample radiograph and open it in the vault | Image and associated metadata are visible |
| 7 | Review the dashboard | Available clinic metrics and charts load |

Use synthetic records and an approved sample image. Confirm the backend is healthy and MongoDB is connected before starting. Record the actual outcome, screenshots and any issues during the faculty demonstration.

## 4. Progress and remaining work

The repository contains implementations for the core workflows above. Successful execution depends on local configuration and available services. This report does not establish that a faculty demonstration has already occurred.

Weeks 8–9 focus on secondary features, integrations, administration and interface polish. Week 10 records automated verification. Week 11 covers deployment preparation. Week 12 consolidates the final report and defense materials.

## 5. Submission checklist

- [ ] Record the demonstration date and supervisor feedback.
- [ ] Attach screenshots or a recording of the completed journey.
- [ ] Record failures and follow-up actions honestly.
- [ ] Present the architecture and roadmap from the Week 12 slides.

