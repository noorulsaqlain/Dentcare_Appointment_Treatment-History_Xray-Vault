# DentCare Auth & RBAC Audit (Phase 1)

> Audit of Authentication, Password Cryptography, Token Management, and Role-Based Access Control.

---

## 1. Authentication Architecture

### 1.1 Password Cryptography
- **Library**: `bcryptjs` in Node.js (salt factor 12).
- **Algorithm**: Standard bcrypt (`$2a$` / `$2b$`).
- **Cost Factor**: `12` rounds (`await bcrypt.genSalt(12)` in `server/models/User.js`).
- **Compatibility with Python**:
  - Python's standard `bcrypt` library (`import bcrypt`) handles 12-round `$2a$` / `$2b$` hashes seamlessly:
    ```python
    import bcrypt

    # Verification:
    bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))
    # Hashing:
    bcrypt.hashpw(plain_password.encode('utf-8'), bcrypt.gensalt(rounds=12)).decode('utf-8')
    ```
  - **Notice**: As per prompt guidelines, do NOT use `passlib` or `python-jose`. Direct `bcrypt` and `PyJWT` must be used.

### 1.2 JWT Token Architecture
- **Algorithm**: `HS256` (HMAC with SHA-256).
- **Token Claims Payload**:
  ```json
  {
    "id": "60d5ec49f1b2c82e88a12345",
    "role": "dentist",
    "iat": 1730278800,
    "exp": 1730883600
  }
  ```
  *(Plus `clinicId` in FastAPI for tenant isolation)*
- **Token Expiry**: Default `7d` (7 days) via `process.env.JWT_EXPIRE || '7d'`.
- **Transmission**: HTTP Header `Authorization: Bearer <token>`. Stored in browser `localStorage` as `dentcare_token`.
- **Refresh Flow**: No refresh token mechanism currently exists in either frontend or backend. On `401 Unauthorized`, frontend interceptor clears `localStorage` and redirects to `/login`.

---

## 2. Middleware Chain Order

In Express (`server/middleware/auth.js`):
1. **`protect` Middleware**:
   - Extracts header `Authorization`.
   - Checks startsWith `'Bearer '`.
   - Verifies JWT using `jwt.verify(token, process.env.JWT_SECRET)`.
   - Fetches user from DB: `await User.findById(decoded.id)`.
   - Fails with 401 `{ success: false, error: 'Not authorized to access this route' }` if missing, invalid, or user not found.
   - Attaches `req.user`.
2. **`authorize(...roles)` Middleware**:
   - Executes strictly AFTER `protect`.
   - Checks if `roles.includes(req.user.role)`.
   - Fails with 403 `{ success: false, error: 'User role <role> is not authorized to access this route' }`.

---

## 3. Role-Permission Matrix

The system defines 4 roles:
- `admin`: Clinic director / system administrator
- `dentist`: Attending dentist / specialist
- `receptionist`: Front desk / scheduling coordinator
- `patient`: Registered clinic patient

| Route Group | Endpoint | `admin` | `dentist` | `receptionist` | `patient` |
|---|---|:---:|:---:|:---:|:---:|
| **Auth** | `POST /api/auth/register` | ✅ | ✅ | ✅ | ✅ |
| **Auth** | `POST /api/auth/login` | ✅ | ✅ | ✅ | ✅ |
| **Auth** | `GET /api/auth/me` | ✅ | ✅ | ✅ | ✅ |
| **Auth** | `PUT /api/auth/profile` | ✅ | ✅ | ✅ | ✅ |
| **Patients** | `GET /api/patients` | ✅ | ✅ | ✅ | ❌ |
| **Patients** | `POST /api/patients` | ✅ | ✅ | ✅ | ❌ |
| **Patients** | `GET /api/patients/:id` | ✅ | ✅ | ✅ | Self only |
| **Patients** | `PUT /api/patients/:id` | ✅ | ✅ | ✅ | ❌ |
| **Patients** | `DELETE /api/patients/:id` | ✅ | ✅ | ❌ | ❌ |
| **Patients** | `GET /api/patients/:id/history` | ✅ | ✅ | ✅ | Self only |
| **Appointments** | `GET /api/appointments/dentists`| ✅ | ✅ | ✅ | ✅ |
| **Appointments** | `GET /api/appointments` | ✅ | ✅ (Own) | ✅ | Self only |
| **Appointments** | `POST /api/appointments` | ✅ | ✅ | ✅ | ❌ |
| **Appointments** | `GET /api/appointments/:id` | ✅ | ✅ | ✅ | Self only |
| **Appointments** | `PUT /api/appointments/:id` | ✅ | ✅ | ✅ | ❌ |
| **Appointments** | `DELETE /api/appointments/:id` | ✅ | ✅ | ❌ | ❌ |
| **Appointments** | `PUT /api/appointments/:id/status` | ✅ | ✅ | ✅ | ❌ |
| **Treatments** | `GET /api/treatments` | ✅ | ✅ | ❌ | ❌ |
| **Treatments** | `POST /api/treatments` | ✅ | ✅ | ❌ | ❌ |
| **Treatments** | `GET /api/treatments/:id` | ✅ | ✅ | ❌ | ❌ |
| **Treatments** | `PUT /api/treatments/:id` | ✅ | ✅ | ❌ | ❌ |
| **XRays** | `GET /api/xrays` | ✅ | ✅ | ❌ | ❌ |
| **XRays** | `POST /api/xrays/upload` | ✅ | ✅ | ❌ | ❌ |
| **XRays** | `GET /api/xrays/:id` | ✅ | ✅ | ❌ | ❌ |
| **XRays** | `DELETE /api/xrays/:id` | ✅ | ✅ | ❌ | ❌ |
| **XRays** | `GET /api/xrays/patient/:id` | ✅ | ✅ | ❌ | ❌ |
| **Dashboard** | `GET /api/dashboard/*` | ✅ | ✅ | ✅ | ❌ |
| **Admin** | `GET /api/admin/*` | ✅ | ❌ | ❌ | ❌ |
| **Admin** | `PUT /api/admin/users/:id/role` | ✅ | ❌ | ❌ | ❌ |
| **Admin** | `DELETE /api/admin/users/:id` | ✅ | ❌ | ❌ | ❌ |
| **AI** | `POST /api/ai/*` | ✅ | ✅ | ❌ | ❌ |
