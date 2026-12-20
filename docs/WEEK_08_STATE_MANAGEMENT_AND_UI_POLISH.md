# Week 8 — Secondary Modules and Third-Party APIs

**Project** DentCare | **Code** PTUT-PRJ-060  
**Repository** [DentCare on GitHub](https://github.com/noorulsaqlain/Dentcare_Appointment_Treatment-History_Xray-Vault)

## 1. Objective

Extend the core clinic workflows with AI-assisted support, notifications and useful list controls. Keep external-service failures visible and preserve a usable interface when a provider is unavailable.

## 2. Implemented features

| Feature | Project implementation | Verification approach |
|---|---|---|
| Dental symptom support | FastAPI calls Gemini through the integration client; the interface displays urgency, suggested next steps and a clinical disclaimer | Submit a synthetic case and identify whether the result is live or basic offline guidance |
| X-ray review | The patient AI workspace accepts supported image uploads and returns cautious observations and follow-up guidance | Use an approved sample image and verify the result and limitations |
| Notifications | Appointment-related notifications are stored in MongoDB and can be listed or marked as read | Create a test appointment and inspect the notification list |
| Search and filtering | Patient and appointment lists expose search or filter controls and paginated results | Search for a synthetic record and change filters |
| List operations | Notification read-all is available alongside individual read actions | Mark test notifications as read and refresh the list |

The AI assistant contains Symptom Triage and X-ray Review. Outputs are educational support and require a dentist’s review. X-ray review can fail when the provider is unavailable. Symptom analysis may return clearly labelled offline guidance.

## 3. External integrations and limitations

Gemini is the implemented AI provider. Appointment notifications are in-app. The reminder endpoint can construct a message, but its response does not demonstrate delivery by an external SMS provider. Live messaging, maps and payment processing are not established by the current implementation. Billing and invoice records should not be described as a payment gateway.

The backend has a background MongoDB reconnection task after startup failure. Availability still depends on the database and network.

## 4. Demonstration evidence

- Record a synthetic symptom request and its reported source.
- Review an approved sample X-ray and note the image limitations.
- Demonstrate list search, filtering and notification read-all.
- Record any provider failures and the displayed fallback.

## 5. Follow-up

External SMS delivery, maps and payment-provider integration remain future work if required by the supervisor. Evaluate provider cost and consent before handling real patient information.

