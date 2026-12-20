# Week 10 — Automated Testing and Verification

**Project** DentCare | **Code** PTUT-PRJ-060  
**Repository** [DentCare on GitHub](https://github.com/noorulsaqlain/Dentcare_Appointment_Treatment-History_Xray-Vault)

## 1. Objective

Document automated functional testing and the project’s existing verification configuration. The academic target is at least 70% coverage of the selected core domain logic.

## 2. Test organization

The backend uses pytest. Tests in backend/tests include clinical rules, appointment slots, list retrieval, functional workflows and Gemini integration behavior. Additional existing suites cover authentication and record access. The frontend uses a Vite production build and includes Playwright test files.

## 3. Existing CI coverage configuration

The GitHub Actions workflow runs pytest with coverage for app.domain and app.services.record_access and applies a 70% minimum to that selected scope. This is a configured threshold. A passing run and its coverage report are needed to establish the achieved percentage for a particular commit.

## 4. Evidence to attach

| Evidence | Source | Status |
|---|---|---|
| Backend test results | GitHub Actions backend job | Attach the run for the submitted commit |
| Coverage percentage | pytest terminal output or coverage XML | Record the measured value from that run |
| Frontend build | GitHub Actions frontend job | Attach the build result |
| End-to-end demonstration | Week 7 journey and Week 12 defense | Record observed outcomes |

The existing workflow also contains automated dependency and source checks. Their outcomes should be taken from the actual workflow run. No independent audit or compliance certification is asserted here.

## 5. Local functional verification

From the backend directory, use the installed Python environment to run pytest. For the configured coverage scope, the workflow uses the following command.

    pytest -q --cov=app.domain --cov=app.services.record_access --cov-report=xml --cov-report=term --cov-fail-under=70

From the frontend directory, run the production build.

    npm run build

Record the commit, date, command and result. External-service tests may require configured services or test doubles. Avoid reporting unmeasured coverage or a passing run without evidence.

## 6. Submission status

The test files and CI configuration are present in the repository. The final measured coverage and workflow result must be attached from the relevant run before claiming that the target has been met.

