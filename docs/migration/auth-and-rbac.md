# Auth & RBAC Audit — DentCare

> Phase A audit of authentication, authorization, and session management.

---

## 1. JWT Token Architecture

### 1.1 Token Generation
- **Location**: `server/models/User.js` → `getSignedJwtToken()` (line 62)
- **Library**: `jsonwebtoken` v9.0.2
- **Algorithm**: HS256 (HMAC-SHA256) — default for `jwt.sign()`
- **Secret**: `process.env.JWT_SECRET`
- **Claims (payload)**:
  ```json
  {
    "id": "<user._id as ObjectId string>",
    "role": "<user.role>",
    "iat": <issued_at_unix>,
    "exp": <expiry_unix>
  }
  ```
- **Expiry**: `process.env.JWT_EXPIRE || '7d'`
  - `.env` has `JWT_EXPIRE=7d`
  - SRS Week 5 doc mentions "30 days" as default — **contradicts code** (code says 7d). Code is source of truth.

### 1.2 Token Delivery
- **Mechanism**: JSON body only (no cookies)
- **Response shape** (login/register):
  ```json
  {
    "success": true,
    "token": "<jwt_string>",
    "user": { "id": "<_id>", "name": "...", "email": "...", "role": "...", "avatar": "..." }
  }
  ```
- **Frontend storage**: `localStorage` keys: `dentcare_token`, `dentcare_user`

### 1.3 Token Transmission
- **Header**: `Authorization: Bearer <token>`
- **Extraction**: `req.headers.authorization.split(' ')[1]` (line 14 of middleware/auth.js)
- **No cookie-based auth**: purely header-based

### 1.4 Token Refresh
- **❌ NO REFRESH TOKEN FLOW** — token is issued once, valid for 7 days, no rotation
- Frontend on 401 → clears localStorage and redirects to `/login`

---

## 2. Password Hashing

### 2.1 Algorithm & Cost
- **Library**: `bcryptjs` v2.4.3
- **Algorithm**: bcrypt (prefix `$2a$`)
- **Salt rounds**: **12** (line 57 of User.js: `bcrypt.genSalt(12)`)
- **Discrepancy**: SRS Week 5 doc says "salt work factor of 10" — **code uses 12**. Code is source of truth.

### 2.2 Hashing Flow
1. `UserSchema.pre('save')` hook fires on every save
2. Checks `this.isModified('password')` — only hashes if password field was changed
3. Generates salt with cost 12, then hashes password

### 2.3 Comparison
- `UserSchema.methods.matchPassword(enteredPassword)` → `bcrypt.compare(enteredPassword, this.password)`
- User fetched with `.select('+password')` to include the excluded field

---

## 3. Authentication Middleware (`server/middleware/auth.js`)

### 3.1 `protect` Middleware
**Order**: First middleware on all protected routes (applied via `router.use(protect)`)

**Flow**:
1. Extract token from `Authorization: Bearer <token>` header
2. If no token → `401 { success: false, error: 'Not authorized to access this route' }`
3. Verify token with `jwt.verify(token, JWT_SECRET)`
4. Fetch user by decoded `id` with `.select('-password')`
5. If user not found → `401 { success: false, error: 'User no longer exists' }`
6. If `user.isActive === false` → `401 { success: false, error: 'User account is deactivated' }`
7. Set `req.user` = fetched user document
8. Call `next()`

**Error on invalid/expired token**: `401 { success: false, error: 'Not authorized to access this route' }`

### 3.2 `authorize(...roles)` Middleware
**Order**: Always after `protect`

**Flow**:
1. Check `req.user.role` against allowed `roles` array
2. If not included → `403 { success: false, error: "User role '...' is not authorized to access this route" }`
3. Otherwise `next()`

---

## 4. Role → Permission Map

### 4.1 Roles Defined
| Role | Description |
|------|-------------|
| `admin` | System administrator, full access |
| `dentist` | Licensed clinician |
| `receptionist` | Front desk coordinator |
| `patient` | Clinic client |

### 4.2 Route-Level RBAC Matrix

| Route Group | Endpoint | admin | dentist | receptionist | patient |
|-------------|----------|-------|---------|--------------|---------|
| **Auth** | POST /register | ✅ | ✅ | ✅ | ✅ (public) |
| | POST /login | ✅ | ✅ | ✅ | ✅ (public) |
| | GET /me | ✅ | ✅ | ✅ | ✅ |
| | PUT /profile | ✅ | ✅ | ✅ | ✅ |
| **Patients** | GET / | ✅ | ✅ | ✅ | ✅ |
| | POST / | ✅ | ✅ | ✅ | ✅ |
| | GET /:id | ✅ | ✅ | ✅ | ✅ |
| | PUT /:id | ✅ | ✅ | ✅ | ✅ |
| | DELETE /:id | ✅ | ✅ | ❌ | ❌ |
| | GET /:id/history | ✅ | ✅ | ✅ | ✅ |
| **Appointments** | GET /dentists | ✅ | ✅ | ✅ | ✅ |
| | GET / | ✅ | ✅ | ✅ | ✅ |
| | POST / | ✅ | ✅ | ✅ | ❌ |
| | GET /:id | ✅ | ✅ | ✅ | ✅ |
| | PUT /:id | ✅ | ✅ | ✅ | ❌ |
| | DELETE /:id | ✅ | ✅ | ❌ | ❌ |
| | PUT /:id/status | ✅ | ✅ | ✅ | ❌ |
| **Treatments** | GET / | ✅ | ✅ | ❌ | ❌ |
| | POST / | ✅ | ✅ | ❌ | ❌ |
| | GET /:id | ✅ | ✅ | ❌ | ❌ |
| | PUT /:id | ✅ | ✅ | ❌ | ❌ |
| **X-Rays** | GET / | ✅ | ✅ | ❌ | ❌ |
| | POST /upload | ✅ | ✅ | ❌ | ❌ |
| | GET /:id | ✅ | ✅ | ❌ | ❌ |
| | DELETE /:id | ✅ | ✅ | ❌ | ❌ |
| | GET /patient/:patientId | ✅ | ✅ | ❌ | ❌ |
| **Dashboard** | GET /stats | ✅ | ✅ | ✅ | ✅ |
| | GET /recent-appointments | ✅ | ✅ | ✅ | ✅ |
| | GET /treatment-trends | ✅ | ✅ | ✅ | ✅ |
| | GET /appointments-by-status | ✅ | ✅ | ✅ | ✅ |
| **Admin** | GET /users | ✅ | ❌ | ❌ | ❌ |
| | PUT /users/:id/role | ✅ | ❌ | ❌ | ❌ |
| | DELETE /users/:id | ✅ | ❌ | ❌ | ❌ |
| | GET /user-stats | ✅ | ❌ | ❌ | ❌ |
| **AI** | POST /analyze-symptoms | ✅ | ✅ | ✅ | ✅ |
| | POST /interpret-xray | ✅ | ✅ | ✅ | ✅ |
| | POST /send-reminder | ✅ | ✅ | ✅ | ✅ |

### 4.3 SRS vs Code RBAC Gaps

| Gap | SRS Says | Code Does | Impact |
|-----|----------|-----------|--------|
| Patient self-service | Patient should "view upcoming appointments, historical care records, and itemized billing" | Patient can see ALL patients, ALL appointments, ALL dashboard data — no data scoping | **Security gap**: no row-level isolation for patient role |
| Receptionist X-Ray access | SRS Week 5 matrix says receptionist "No Access" to X-Ray | Code enforces `authorize('admin', 'dentist')` on X-Ray routes — consistent | ✅ Correct |
| Receptionist treatments | SRS says "Read Only" | Code enforces `authorize('admin', 'dentist')` — receptionist blocked entirely | Minor: receptionist can't even read treatments |

---

## 5. Middleware Execution Order

```
Request
  → cors()              (origins: localhost:5173, 127.0.0.1:5173)
  → helmet()            (crossOriginResourcePolicy: false)
  → morgan('dev')       (HTTP logging)
  → express.json()      (limit: 50mb)
  → express.urlencoded()(extended: true, limit: 50mb)
  → express.static()    (/uploads → static serving)
  → Router middleware    (per-route: protect → authorize → controller)
  → errorHandler        (global catch-all)
```

### Notes:
- **No rate limiting** in code despite SRS Week 5 mentioning `express-rate-limiter` (100 req/15min). Not installed or configured.
- **No request-id middleware** currently
- **Body size limit**: 50MB (very generous — allows large base64 payloads)
- **CORS**: Only allows `localhost:5173` origins — will need updating for production

---

## 6. Frontend Auth Flow (`client/src/context/AuthContext.jsx`)

1. **Login**: POST `/api/auth/login` → stores `token` and `user` in localStorage
2. **Init**: On mount, if token exists → GET `/api/auth/me` to validate → updates state
3. **Interceptor**: Axios request interceptor attaches `Authorization: Bearer <token>`
4. **401 handling**: Axios response interceptor on 401 → clears localStorage → redirects to `/login` (except on login/register pages)
5. **Logout**: Clears localStorage, resets state
6. **ProtectedRoute**: Checks `isAuthenticated` from context, redirects to `/login` if not
7. **Admin route guard**: Nested ProtectedRoute with `roles={['admin']}`

---

## 7. Security Concerns for Migration

| Concern | Detail |
|---------|--------|
| No refresh tokens | Single long-lived JWT (7d). Acceptable for this use case but noted. |
| No CSRF protection | Not needed since auth is Bearer token only, no cookies |
| No token blacklist | If user is deactivated, existing tokens remain valid until checked against DB on each request (protect middleware does this) |
| JWT secret in .env | Currently a static string. Should be >= 256 bits of entropy per SRS. |
| No login audit logging | Login events not recorded in AuditLog |
| Registration is public | Anyone can register with any role (admin, dentist, etc.) — **major security gap** |
