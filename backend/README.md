# DentCare Backend (FastAPI)

Production-ready asynchronous Python backend for DentCare dental clinic management system.

## Features
- **FastAPI + Pydantic v2**: High performance, contract validation, and auto-generated OpenAPI docs.
- **Async PyMongo**: Native non-blocking MongoDB interactions with strict multi-tenant `clinicId` repository scoping.
- **Enterprise RBAC**: Role-based access control for `admin`, `dentist`, `receptionist`, and `assistant`.
- **Race-Safe Appointment Booking**: Atomic reservation locks to prevent double-booking.
- **Secure X-Ray Vault**: Magic-byte verified file uploads and authenticated streaming endpoints.
- **Clinical AI Support**: Gemini & OpenAI integrations for diagnosis decision support.

## Setup & Running

### 1. Requirements
- Python 3.11+
- MongoDB 6.0+

### 2. Environment Setup
```bash
# Using uv (recommended)
uv venv .venv --python 3.11
.venv\Scripts\activate
uv pip install -r requirements.txt
```

### 3. Running Locally
```bash
uvicorn app.main:app --reload --port 8000
```
API Documentation will be available at: `http://localhost:8000/docs`

### 4. Running Tests
```bash
pytest
```
