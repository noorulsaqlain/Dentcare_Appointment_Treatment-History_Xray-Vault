# Week 11 — Cloud Deployment and CI/CD

**Project** DentCare | **Code** PTUT-PRJ-060  
**Repository** [DentCare on GitHub](https://github.com/noorulsaqlain/Dentcare_Appointment_Treatment-History_Xray-Vault)

## 1. Objective

Prepare a cloud deployment of the React frontend, FastAPI backend and MongoDB database. Verify the deployed application and its health endpoint once public services are configured.

## 2. Deployment configuration

The root render.yaml defines a Render web service for the backend and a static frontend service. The backend runs Uvicorn and uses /health for readiness. The frontend build produces dist and uses a rewrite for client-side routes. MongoDB Atlas can provide persistent storage. The Blueprint is configuration evidence and does not establish that services are already deployed.

## 3. Required configuration

Set environment values in the hosting provider’s private settings. Use the actual public hostnames assigned by the provider.

| Component | Configuration |
|---|---|
| Backend | MongoDB URI and database name, matching Clerk configuration, staff account settings and Gemini API key for live AI |
| Frontend | VITE_API_URL pointing to the public API base and VITE_CLERK_PUBLISHABLE_KEY for the matching Clerk application |
| Origins | Configure the backend frontend-origin settings for the deployed site |
| Storage | Use the configured persistent MongoDB X-ray storage option for the hosted service |

Never commit credentials, patient records or private environment files. Free hosting availability, quotas and costs depend on provider terms and usage.

## 4. CI workflow

The repository’s GitHub Actions workflow runs backend tests with a coverage threshold and builds the frontend. It also includes existing automated dependency and source checks. A production health job runs when the PRODUCTION_HEALTH_URL repository variable is configured.

## 5. Production verification record

| Check | Evidence to record |
|---|---|
| Public frontend | Actual HTTPS URL and successful page load |
| API readiness | Actual /health URL and response showing database readiness |
| Patient and staff sign-in | Successful workspace entry using configured test accounts |
| Persistent data | Synthetic record remains available after refreshing |
| AI integration | Result from an approved synthetic request and its source |
| CI | GitHub Actions run link for the deployed commit |

## 6. Deployment status

No public deployment URL or production health result is recorded in this report. Connect the repository to the hosting account, configure the services and record the actual URLs and results after deployment. Free services may sleep and take time to respond after inactivity.

