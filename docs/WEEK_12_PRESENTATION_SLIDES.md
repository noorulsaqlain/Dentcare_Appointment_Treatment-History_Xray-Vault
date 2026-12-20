# Week 12 — Final Viva Presentation

**Project** DentCare — Dental Clinic Appointment, Treatment History & X-Ray Vault  
**Project code** PTUT-PRJ-060  
**Repository** [DentCare on GitHub](https://github.com/noorulsaqlain/Dentcare_Appointment_Treatment-History_Xray-Vault)

## Slide 1 — Title

DentCare  
Dental Clinic Appointment, Treatment History & X-Ray Vault  
Final Year Project — Final Viva

Presenter and supervisor names can be added before the defense.

**Speaker note** Introduce the project and its focus on dental clinic workflows.

## Slide 2 — Problem and objectives

- Patient information can be scattered across paper files and messages.
- Appointment coordination and treatment history need consistent records.
- Radiographs need to be associated with the correct patient.
- DentCare brings these workflows into a shared application.

**Speaker note** Explain the practical problem without unsupported statistics.

## Slide 3 — Architecture

- Frontend — React and Vite
- Backend — Python FastAPI and Pydantic
- Database — MongoDB and async PyMongo
- Integrations — Clerk and Gemini
- Delivery — Render configuration and GitHub Actions

**Speaker note** Describe a browser request passing through the API to the database.

## Slide 4 — Core features

- Patient profiles and history
- Appointment scheduling and conflict checks
- Treatment records and billing
- X-ray Vault and image viewing
- Dashboards, administration and notifications

## Slide 5 — AI assistant

- Symptom Triage provides suggested next steps.
- X-ray Review provides cautious image observations.
- Outputs need a dentist’s review.
- Basic symptom guidance may appear when live AI is unavailable.

**Speaker note** Demonstrate with synthetic information and explain that AI is not a diagnosis.

## Slide 6 — Live demonstration

1. Sign in using a configured test account.
2. Create a synthetic patient and schedule an appointment.
3. Demonstrate an overlapping booking response.
4. Add a treatment and open the history.
5. View an approved sample radiograph.
6. Open the patient AI workspace and show the two tools.
7. Review the dashboard and notifications.

**Speaker note** Prepare a local backup and screenshots in case an external service is unavailable.

## Slide 7 — Verification and deployment

- Pytest functional suites and frontend build
- CI coverage threshold for selected core logic
- Render deployment configuration and health endpoint
- Actual test results and public URLs to be added from the submitted run

**Speaker note** Show the relevant CI run and deployed health result if available. Do not claim a measured percentage without its report.

## Slide 8 — Limitations and future work

- AI outputs require clinical review.
- External messaging, maps and payment processing remain future integrations.
- Hosting and external services depend on provider availability.
- Future work includes richer imaging and usability evaluation.

## Slide 9 — Conclusion and questions

DentCare connects patient, appointment, treatment and radiograph workflows in a modular web application.

**Speaker note** Thank the faculty and invite questions.

