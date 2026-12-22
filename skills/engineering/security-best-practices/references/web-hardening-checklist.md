# Web application hardening checklist

Use this general checklist alongside the language- and framework-specific references selected by the parent skill. The parent skill's project overrides and TLS guidance remain authoritative.

Adapted from the `security-and-hardening` skill by Addy Osmani, MIT licensed: see [LICENSE-web-hardening-checklist.txt](LICENSE-web-hardening-checklist.txt).

## Boundary routing

| Trust boundary | Apply these sections |
|---|---|
| Input handling | Boundary validation, injection prevention, output encoding, file uploads |
| Authentication/session | Password hashing, authorization, cookie protection, rate limiting |
| Data storage | Parameterized queries, secrets handling, privacy-safe logging and responses |
| External integrations | HTTPS, CORS allowlists, dependency review, callback and upload boundaries |

## The Three-Tier Boundary System

### 1. Always Do (No Exceptions)
- **Boundary Validation:** Validate all external input at the system boundaries (using schemas like Zod/Joi).
- **Parameterized Queries:** Parameterize all database queries. **Never** concatenate user input into SQL/NoSQL statements.
- **Output Encoding:** Encode output to prevent Cross-Site Scripting (XSS). Rely on framework auto-escaping; do not bypass it.
- **Secure Transport:** Mandate HTTPS for all external API and web communications.
- **Cryptographic Hashing:** Hash user passwords with robust, slow algorithms (bcrypt, scrypt, or argon2) before storage.
- **Security Headers:** Set secure headers (`CSP`, `HSTS`, `X-Frame-Options`, `X-Content-Type-Options`).
- **Session Protection:** Secure cookie boundaries using `httpOnly`, `secure`, and `sameSite` properties.
- **Dependency Auditing:** Perform regular audits (`npm audit` / `cargo audit`) as a blocking release gate.

### 2. Ask First (Requires Human/Operator Review)
- Deploying custom authentication schemas or changing core auth workflows.
- Storing new categories of sensitive user data or PII parameters.
- Incorporating new third-party services, APIs, or database integrations.
- Modifying Cross-Origin Resource Sharing (`CORS`) whitelist origins.
- Integrating file upload handlers or processing unstructured file directories.
- Relaxing rate-limiting thresholds or custom throttle windows.
- Granting elevated privileges, scopes, or system access rules.

### 3. Never Do (Hard Rules)
- **No Secrets in Code:** Never commit API credentials, tokens, SSH keys, or passwords to git version control.
- **No Sensitive Logs:** Never log credentials, cleartext tokens, or complete payment parameters.
- **Client-Side Assumptions:** Never treat client-side validation as a security boundary. Always validate on the server.
- **No Bypassing Headers:** Never disable security headers or CORS protection for developer convenience.
- **No Dynamic Execution:** Never utilize `eval()`, `new Function()`, or `innerHTML` with user-supplied strings.
- **No Client Sessions:** Never persist session tokens in client-accessible browser storage (e.g., `localStorage`).
- **No Internal Details:** Never expose detailed server stack traces or internal configuration errors to end users.

## OWASP Top 10 Prevention Patterns

### A. Injection Prevention
- ❌ **Bad (Vulnerable to SQL Injection):**
  ```javascript
  const query = `SELECT * FROM users WHERE id = '${userId}'`;
  ```
- ✓ **Good (Parameterized Input):**
  ```javascript
  const user = await db.query('SELECT * FROM users WHERE id = $1', [userId]);
  ```
- ✓ **Good (ORM Parameterization):**
  ```javascript
  const user = await prisma.user.findUnique({ where: { id: userId } });
  ```

### B. Secure Authentication
- **Secure Password Hashing (Node.js):**
  ```javascript
  import { hash, compare } from 'bcrypt';

  const SALT_ROUNDS = 12;
  const hashedPassword = await hash(plaintextPassword, SALT_ROUNDS);
  const isValid = await compare(plaintextPassword, hashedPassword);
  ```
- **Cookie Session Hardening:**
  ```javascript
  app.use(session({
    secret: process.env.SESSION_SECRET, // From env variables, never hardcoded
    resave: false,
    saveUninitialized: false,
    cookie: {
      httpOnly: true,     // Block JavaScript read access (prevent XSS token theft)
      secure: true,       // Force transmission over HTTPS only
      sameSite: 'lax',    // Mitigate Cross-Site Request Forgery (CSRF)
      maxAge: 24 * 60 * 60 * 1000,
    },
  }));
  ```

### C. Cross-Site Scripting (XSS) Mitigation
- ❌ **Bad:**
  ```javascript
  element.innerHTML = userInput;
  ```
- ✓ **Good (Framework Escaping):**
  ```jsx
  return <div>{userInput}</div>; // React automatically escapes strings
  ```
- ✓ **Good (Explicit Sanitization):**
  ```javascript
  import DOMPurify from 'dompurify';
  const cleanHtml = DOMPurify.sanitize(userInput);
  ```

### D. Scoped Access Control
```javascript
app.patch('/api/tasks/:id', authenticate, async (req, res) => {
  const task = await taskService.findById(req.params.id);

  // Programmatic access checking: Verify ownership
  if (task.ownerId !== req.user.id) {
    return res.status(403).json({
      error: { code: 'FORBIDDEN', message: 'Not authorized to modify this resource' }
    });
  }

  const updated = await taskService.update(req.params.id, req.body);
  return res.json(updated);
});
```

### E. Security Headers & CORS Limits
```javascript
import helmet from 'helmet';
app.use(helmet());

// Tight Content Security Policy (CSP)
app.use(helmet.contentSecurityPolicy({
  directives: {
    defaultSrc: ["'self'"],
    scriptSrc: ["'self'"],
    styleSrc: ["'self'", "'unsafe-inline'"],
    imgSrc: ["'self'", 'data:', 'https:'],
    connectSrc: ["'self'"],
  },
}));

// Strictly bound CORS Origins
app.use(cors({
  origin: process.env.ALLOWED_ORIGINS?.split(',') || 'http://localhost:3000',
  credentials: true,
}));
```

## Input Validation Patterns (Zod Schema)

Validate untrusted inputs immediately at system boundaries:

```typescript
import { z } from 'zod';

const CreateTaskSchema = z.object({
  title: z.string().min(1).max(200).trim(),
  description: z.string().max(2000).optional(),
  priority: z.enum(['low', 'medium', 'high']).default('medium'),
  dueDate: z.string().datetime().optional(),
});

app.post('/api/tasks', async (req, res) => {
  const result = CreateTaskSchema.safeParse(req.body);
  if (!result.success) {
    return res.status(422).json({
      error: {
        code: 'VALIDATION_ERROR',
        message: 'Invalid input',
        details: result.error.flatten(),
      },
    });
  }
  // Safe parsed output is statically typed and cleaned
  const task = await taskService.create(result.data);
  return res.status(201).json(task);
});
```

## File Upload Boundaries

Validate file metadata before executing filesystem transfers:

```typescript
const ALLOWED_MIMETYPES = ['image/jpeg', 'image/png', 'image/webp'];
const MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024; // 5MB

function validateUpload(file: UploadedFile) {
  if (!ALLOWED_MIMETYPES.includes(file.mimetype)) {
    throw new ValidationError('File extension or media type not allowed');
  }
  if (file.size > MAX_FILE_SIZE_BYTES) {
    throw new ValidationError('File size exceeds safety limit of 5MB');
  }
  // Check magic byte signatures if uploading to public endpoints
}
```

## Dependency Triage Protocol (`npm audit`)

```text
npm audit reports a vulnerability
├── Severity: critical or high
│   ├── Is the vulnerable code reachable in your app?
│   │   ├── YES --> Fix immediately (update, patch, or replace the dependency)
│   │   └── NO (dev-only dep, unused code path) --> Fix soon, but not a blocker
│   └── Is a fix available?
│       ├── YES --> Update to the patched version
│       └── NO --> Check for workarounds, consider replacing the dependency, or add to allowlist with a review date
├── Severity: moderate
│   ├── Reachable in production? --> Fix in the next release cycle
│   └── Dev-only? --> Fix when convenient, track in backlog
└── Severity: low
    └── Track and fix during regular dependency updates
```

## Rate Limiting & Throttling
```javascript
import rateLimit from 'express-rate-limit';

// Standard API limit
app.use('/api/', rateLimit({
  windowMs: 15 * 60 * 1000, // 15 mins
  max: 100,
  standardHeaders: true,
  legacyHeaders: false,
}));

// Strict limit for authentication ports
app.use('/api/auth/', rateLimit({
  windowMs: 15 * 60 * 1000,
  max: 10, // Max 10 attempts
}));
```

## Secrets Boundary Audit
Verify that `.gitignore` prevents secrets leakage:
```text
.env
.env.local
.env.*.local
*.pem
*.key
```

Execute a pre-commit verification:
```bash
git diff --cached | grep -i "password\|secret\|api_key\|token"
```

## Companion review checklist

Use this checklist before authorizing a change window or signing off on pull requests containing security-relevant adjustments.

## 1. Authentication & Session Hardening
- [ ] **Slow Password Hashing:** Are passwords hashed on the server using slow algorithms with custom salts (e.g., bcrypt salt rounds ≥ 12, or argon2 parameters)?
- [ ] **Cookie Security Flags:** Are session cookies explicitly set with `httpOnly=true` (preventing script read access), `secure=true` (forcing SSL transport), and `sameSite='lax'` (mitigating CSRF)?
- [ ] **Rate Limiting:** Are authentication and password-reset endpoints protected by a strict rate limiter (e.g., maximum 10 attempts per 15-minute window)?
- [ ] **Session Expiry:** Do session and password reset tokens enforce tight, deterministic expiration thresholds?

## 2. Authorization & Scoped Boundaries
- [ ] **Least Privilege Checked:** Does every API endpoint verify that the requesting user's identity is authorized to access the specific resource requested (e.g., verifying `resource.ownerId === req.user.id` on server)?
- [ ] **RBAC/ABAC Validation:** If actions require administrative privileges, are user roles verified on the server side prior to execution?
- [ ] **Secure Defaults:** Is the authorization mechanism "deny-by-default" for unauthenticated or unmapped routes?

## 3. Input Validation & Query Parameterization
- [ ] **Boundary Schema Validation:** Is all incoming data (request body, headers, query parameters, path variables) validated immediately at the entrypoint using schemas (e.g., Zod or Joi)?
- [ ] **No Raw Concatenation:** Are all database queries parameterized? Absolutely verify that no user-supplied strings are interpolated or concatenated into SQL, NoSQL, or shell execution strings.
- [ ] **Strict Types:** Are parsed input types strictly defined and enforced (e.g., parsing strings to integers, asserting enums, and trimming inputs)?

## 4. Cross-Site Scripting (XSS) Prevention
- [ ] **Secure Output Encoding:** Is all user-supplied data encoded before being rendered into HTML? (Rely on framework-native escaping, such as React's standard element rendering, and verify that bypasses like `dangerouslySetInnerHTML` are not used without DOMPurify).
- [ ] **Strict Content Security Policy:** Is a Content Security Policy (CSP) header active, blocking unapproved inline scripts and limiting connections to approved domain hosts?

## 5. Secrets and Privacy Hardening
- [ ] **No Hardcoded Secrets:** Verify that no private API keys, credentials, tokens, or encryption passwords exist in source files, comments, or git version history.
- [ ] **Strict Gitignore:** Are files containing credentials (like `.env`, `.env.local`, `.env.*.local`, `*.pem`, `*.key`) explicitly ignored in `.gitignore`?
- [ ] **Sanitized Logs:** Verify that no sensitive variables (passwords, complete credit card numbers, auth tokens, PII) are passed to logging, error reporting, or crash tracking frameworks.
- [ ] **Sanitized API Reponses:** Are database objects filtered or stripped of internal credentials (like `passwordHash` or `resetToken`) before returning response payloads?

## 6. Infrastructure & Deployment Boundaries
- [ ] **Strict CORS Whitelisting:** Is the Access-Control-Allow-Origin header constrained to verified domain hosts? Avoid wildcard (`*`) configurations for endpoints processing cookies or sessions.
- [ ] **Clean Errors:** Are server errors abstracted? Stack traces and detailed backend crash records must be printed to server-side logs only, returning generic, non-disclosing error codes (like `INTERNAL_SERVER_ERROR`) to users.
- [ ] **Dependency Audit:** Has `npm audit` or equivalent dependency scanners been run and verified clear of critical or high-severity vulnerabilities?
