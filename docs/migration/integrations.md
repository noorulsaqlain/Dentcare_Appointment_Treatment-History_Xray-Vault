# Integrations Audit — DentCare

> Phase A audit of all external integrations, APIs, and third-party services.

---

## 1. Gemini AI — Clinical Decision Support

### 1.1 Overview
- **Purpose**: AI-assisted dental symptom analysis with differential diagnosis
- **Endpoint called**: `POST /api/ai/analyze-symptoms`
- **Controller**: `server/controllers/aiController.js` → `analyzeSymptoms()` (line 40)

### 1.2 Integration Details

| Aspect | Detail |
|--------|--------|
| **External API** | Google Gemini REST API |
| **URL** | `https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={API_KEY}` |
| **Method** | POST |
| **Auth** | API key as query parameter |
| **HTTP Client** | Native `fetch()` (Node.js built-in) |
| **Model** | `gemini-1.5-flash` |
| **Request** | JSON with `contents[].parts[].text` prompt |
| **Response parsing** | Extracts `candidates[0].content.parts[0].text` → strips markdown code fences → JSON.parse |

### 1.3 Environment Variables

| Variable | Required | Default | Used In |
|----------|----------|---------|---------|
| `GEMINI_API_KEY` | ❌ Optional | — | `aiController.js` line 48 |

### 1.4 Fallback Behavior
- If `GEMINI_API_KEY` is not set OR if the API call fails → falls back to **local rule-based clinical engine** (lines 94–136)
- Fallback uses keyword matching on symptoms string to categorize into: `checkup`, `cavity`, `root-canal`, `extraction`, `panoramic`
- Returns hardcoded clinical knowledge from `fallbackKnowledge` object (lines 8–34)
- Response includes `source: 'dentcare-clinical-rule-engine'` vs `source: 'gemini-1.5-flash'`

### 1.5 Migration Notes
- Replace `fetch()` with `httpx.AsyncClient`
- Keep same API URL and key structure
- Preserve fallback logic exactly
- Error from Gemini should not propagate to client — handled via try/catch with `console.warn`

---

## 2. X-Ray Interpretation (Rule-Based Only)

### 2.1 Overview
- **Purpose**: Interpret dental X-ray observations based on modality type
- **Endpoint**: `POST /api/ai/interpret-xray`
- **Controller**: `server/controllers/aiController.js` → `interpretXRay()` (line 146)

### 2.2 Integration Details
- **No external API call** — purely local rule-based response
- Uses `fallbackKnowledge` dictionary keyed by X-ray type
- Returns hardcoded findings and recommendations

### 2.3 Migration Notes
- Straightforward port — no external dependencies
- Response shape must be preserved exactly

---

## 3. Appointment Reminder / Notification (Simulated)

### 3.1 Overview
- **Purpose**: Simulated SMS/WhatsApp appointment reminder
- **Endpoint**: `POST /api/ai/send-reminder`
- **Controller**: `server/controllers/aiController.js` → `sendAppointmentReminder()` (line 172)

### 3.2 Integration Details
- **No real SMS/WhatsApp integration** — entirely simulated
- Generates a `messageId` with `MSG-{timestamp}-{random}`
- Returns simulated dispatch result with status `DELIVERED`
- Constructs a template message string

### 3.3 Migration Notes
- Port as-is — no external service to connect to
- Preserve response shape and simulated behavior

---

## 4. File Storage — X-Ray Images

### 4.1 Overview
- **Purpose**: Store dental radiograph images on disk
- **Upload middleware**: `server/middleware/upload.js` (Multer)
- **Storage path**: `server/uploads/xrays/`

### 4.2 Configuration

| Aspect | Detail |
|--------|--------|
| **Library** | `multer` v1.4.5-lts.1 |
| **Storage type** | Disk storage |
| **Destination** | `server/uploads/xrays/` (auto-created if missing) |
| **Filename** | `{timestamp}-{random}-{originalname_sanitized}` |
| **Field name** | `file` (single file upload) |
| **Max file size** | 10 MB |
| **Allowed types** | Extension: `jpeg, jpg, png, gif, webp, dicom`; MIME: same or contains `dicom` |
| **Static serving** | `express.static(path.join(__dirname, 'uploads'))` at `/uploads` |

### 4.3 Environment Variables

| Variable | Required | Default | Used In |
|----------|----------|---------|---------|
| `UPLOAD_PATH` | ❌ | `./uploads` | `.env` only (not actually used in code — middleware hardcodes path) |

### 4.4 Migration Notes
- Replace Multer with Python file handling (e.g., `python-multipart` with FastAPI's `UploadFile`)
- Must recreate same directory structure
- **Security improvement opportunity**: serve files through authenticated endpoint instead of static
- Validate file magic bytes (not just extension/MIME)
- Sanitize filenames more thoroughly

---

## 5. MongoDB — Database

### 5.1 Configuration

| Aspect | Detail |
|--------|--------|
| **Library** | `mongoose` v8.0.3 |
| **Connection** | `server/config/db.js` |
| **Primary URI** | `process.env.MONGO_URI` (default: `mongodb://localhost:27017/dentcare`) |
| **Timeout** | 2 seconds for initial connection attempt |
| **Fallback** | `mongodb-memory-server` (in-memory) with auto-seed if external DB unavailable |
| **Retry** | If both fail, retries external URI every 5 seconds |

### 5.2 Environment Variables

| Variable | Required | Default | Used In |
|----------|----------|---------|---------|
| `MONGO_URI` | ❌ | `mongodb://localhost:27017/dentcare` | `config/db.js` |

### 5.3 Migration Notes
- Replace Mongoose with async PyMongo (Motor is deprecated — check native async support)
- Or use Beanie ODM if it supports native async PyMongo driver
- Keep same database name and collection structure
- In-memory fallback (`mongomock` or similar) for development/testing
- Connection retry logic should be preserved

---

## 6. Email Service

- **❌ NOT IMPLEMENTED** — no email integration in codebase
- SRS does not explicitly require email, but appointment confirmations would benefit from it

---

## 7. Environment Variables Summary

| Variable | File | Required | Default | Purpose |
|----------|------|----------|---------|---------|
| `MONGO_URI` | `.env` | ❌ | `mongodb://localhost:27017/dentcare` | MongoDB connection string |
| `JWT_SECRET` | `.env` | ✅ (app won't fail but insecure without) | — | JWT signing secret |
| `JWT_EXPIRE` | `.env` | ❌ | `7d` | JWT token expiry duration |
| `PORT` | `.env` | ❌ | `5000` | Server port |
| `NODE_ENV` | `.env` | ❌ | `development` | Environment mode |
| `UPLOAD_PATH` | `.env` | ❌ | `./uploads` | Upload directory (unused in code) |
| `GEMINI_API_KEY` | not in `.env` | ❌ | — | Google Gemini API key |

---

## 8. NPM Dependencies (Production)

| Package | Version | Purpose | Python Equivalent |
|---------|---------|---------|-------------------|
| `express` | ^4.18.2 | Web framework | `fastapi` + `uvicorn` |
| `mongoose` | ^8.0.3 | MongoDB ODM | `motor` (async pymongo) or `beanie` |
| `bcryptjs` | ^2.4.3 | Password hashing | `bcrypt` or `passlib[bcrypt]` |
| `jsonwebtoken` | ^9.0.2 | JWT auth | `python-jose[cryptography]` or `PyJWT` |
| `cors` | ^2.8.5 | CORS middleware | FastAPI `CORSMiddleware` |
| `helmet` | ^7.1.0 | Security headers | Custom middleware or `starlette-security-headers` |
| `morgan` | ^1.10.0 | HTTP logging | Python `logging` + `uvicorn` access logs |
| `multer` | ^1.4.5-lts.1 | File upload | FastAPI `UploadFile` + `python-multipart` |
| `express-validator` | ^7.0.1 | Input validation | Pydantic v2 |
| `dotenv` | ^16.3.1 | Env loading | `pydantic-settings` |
