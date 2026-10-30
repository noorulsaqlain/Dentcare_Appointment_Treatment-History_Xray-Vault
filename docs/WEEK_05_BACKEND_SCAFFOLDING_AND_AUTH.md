# 📑 Week 5: Backend Scaffolding, Authentication & RBAC Engine
**Project Code:** PTUT-PRJ-060  
**Project Title:** DentCare – Dental Clinic Appointment, Treatment History & X-Ray Vault  
**Academic Milestone:** Week 5 of 12  

---

## 1. Executive Summary & Architecture Objective
Week 5 establishes the hardened foundation for the DentCare application tier. The objective is to construct a production-ready Express.js REST server incorporating stateless JSON Web Token (JWT) authentication, multi-role authorization guards (RBAC), multi-tenant data isolation (`clinicId`), and immutable audit logging.

```
========================================================================================
                          EXPRESS REQUEST / RESPONSE LIFECYCLE
========================================================================================
Client Request (HTTPS / TLS 1.3)
   │
   ▼
[Helmet & CORS Middleware] ──────> Enforces HTTP Security Headers & Origin Whitelisting
   │
   ▼
[Express Rate Limiter] ──────────> Protects against Brute-Force & Denial-of-Service (100 req/15min)
   │
   ▼
[JSON Body Parser & Morgan] ─────> Deserializes JSON payloads & Logs API access latency
   │
   ▼
[JWT Authentication Guard] ──────> Extracts Bearer token, verifies signature, decodes req.user
   │
   ▼
[RBAC Authorization Guard] ──────> Checks req.user.role against permissible endpoint roles
   │
   ▼
[Controller Business Logic] ─────> Executes domain transaction with Mongoose ODM
   │
   ▼
[Audit Logging Engine] ──────────> Records action, actor ID, target entity, and IP address
   │
   ▼
Response JSON { success: true, data: [...] }
========================================================================================
```

---

## 2. Stateless JWT Authentication Engine

### 2.1 Cryptographic Protocol
- **Algorithm:** HMAC using SHA-256 (`HS256`)
- **Key Derivation:** Cryptographically random secret `JWT_SECRET`
- **Token Lifespan:** Configurable through `JWT_EXPIRE` (Default: 30 days)
- **Password Hashing:** `bcryptjs` with work factor / cost parameter of 10 salt rounds

### 2.2 Token Structure & Payload
```json
{
  "header": {
    "alg": "HS256",
    "typ": "JWT"
  },
  "payload": {
    "id": "6708f5a28b1234a90f111222",
    "role": "dentist",
    "clinicId": "CLINIC-MAIN",
    "iat": 1728639600,
    "exp": 1731231600
  }
}
```

### 2.3 Authentication Middleware Implementation (`server/middleware/auth.js`)
```javascript
const jwt = require('jsonwebtoken');
const User = require('../models/User');

exports.protect = async (req, res, next) => {
  let token;
  if (req.headers.authorization && req.headers.authorization.startsWith('Bearer')) {
    token = req.headers.authorization.split(' ')[1];
  }
  if (!token) {
    return res.status(401).json({ success: false, error: 'Not authorized to access this route' });
  }

  try {
    const decoded = jwt.verify(token, process.env.JWT_SECRET);
    req.user = await User.findById(decoded.id).select('-password');
    if (!req.user || !req.user.isActive) {
      return res.status(401).json({ success: false, error: 'User is inactive or no longer exists' });
    }
    next();
  } catch (err) {
    return res.status(401).json({ success: false, error: 'Token signature invalid or expired' });
  }
};
```

---

## 3. Role-Based Access Control (RBAC) Matrix

DentCare supports four distinct organizational roles with strictly enforced principle of least privilege:

| User Role | Patient Records | Appointments | Treatments | X-Ray Vault | Admin Directory |
|---|---|---|---|---|---|
| **Admin** | Read, Create, Edit, Delete | Read, Create, Edit, Delete | Read, Create, Edit | Full Access | Full Access |
| **Dentist** | Read, Create, Edit | Read, Create, Edit, Delete | Full Clinical Access | Upload, View, Tag | Read Only |
| **Receptionist** | Read, Create, Edit | Read, Create, Edit, Status | Read Only | No Access | No Access |
| **Patient** | Read Self Profile | Read Own Appointments | View Own History | View Own Scans | No Access |

### RBAC Middleware Implementation
```javascript
exports.authorize = (...roles) => {
  return (req, res, next) => {
    if (!req.user || !roles.includes(req.user.role)) {
      return res.status(403).json({
        success: false,
        error: `User role '${req.user ? req.user.role : 'anonymous'}' is not authorized to access this resource`
      });
    }
    next();
  };
};
```

---

## 4. Multi-Tenant Architecture & Data Partitioning
To prepare DentCare for scaling across branch locations or multi-clinic groups, all primary domain models incorporate a partitioned tenancy key:
- `clinicId: { type: String, default: 'CLINIC-MAIN', index: true }`
- Applied across: `Patient`, `Appointment`, `Treatment`, `XRay`, `AuditLog`.
- Every mutation automatically inherits the logged-in context tenant key, preventing cross-tenant leakage.

---

## 5. Security Audit Logging Engine (`AuditLog.js`)
Medical data protection regulations (including HIPAA-inspired baseline requirements) mandate indelible logging of all sensitive administrative and clinical modifications.

```javascript
const AuditLogSchema = new mongoose.Schema({
  action: { type: String, required: true },       // CREATE, UPDATE, DELETE, VIEW
  entity: { type: String, required: true },       // PATIENT, TREATMENT, APPOINTMENT, XRAY
  entityId: { type: mongoose.Schema.Types.ObjectId },
  performedBy: { type: mongoose.Schema.Types.ObjectId, ref: 'User', required: true },
  details: { type: mongoose.Schema.Types.Mixed },
  ipAddress: { type: String },
  clinicId: { type: String, default: 'CLINIC-MAIN', index: true },
  createdAt: { type: Date, default: Date.now, index: true }
});
```

---

## 6. Week 5 Verification Gate & Verification Protocol
1. **JWT Generation & Verification:** 100% token signature validity verified via automated mocha/node assertions.
2. **Brute-Force Guard:** Rapid successive authentication attempts throttled at 10 requests per minute on `/api/auth/login`.
3. **Password Security:** All stored passwords verified as 60-character bcrypt hash strings (`$2a$10$...`); plaintext passwords never persist or log.
4. **RBAC Boundary Enforcement:** Unauthorized role access returns HTTP `403 Forbidden` with standardized JSON error schemas.
