# Security Design

Project: BD25 Crowd Insights  
Scope: design controls for authentication, authorization, upload safety, audit and privacy

## Security Principles

- Enforce permissions in the FastAPI layer for every protected endpoint.
- Use role-based access control with Viewer, Analyst and Administrator.
- Preserve traceability without collecting unnecessary personal data.
- Treat uploaded files as untrusted input.
- Avoid logging passwords, secrets, full tokens or unnecessary personal data.
- Return stable, user-safe errors without stack traces.

## Authentication

The implementation uses secure HTTP-only cookie sessions backed by the database.

Minimum controls:

- Passwords stored only as salted password hashes.
- Login success and failure audited.
- Current-user endpoint returns role and permissions.
- Session expiry is enforced by the API.
- Logout invalidates stateful sessions where used.

Implemented controls, 2026-07-30:

- New and changed passwords are hashed with Argon2 through `argon2-cffi`.
- Legacy PBKDF2 hashes from the earlier scaffold can still verify and are upgraded to Argon2 on successful login.
- The browser receives only an opaque random `bd25_session` token in an HTTP-only cookie.
- The database stores only an HMAC-SHA256 hash of the session token, plus expiry and revocation fields.
- Default session duration is 480 minutes, configurable with `AUTH_SESSION_MINUTES`.
- Inactive users receive the same generic login failure as unknown users or wrong passwords.
- Failed login attempts are rate limited in-process by email/IP key. This is suitable for the local assessment demo; production should move this counter to shared infrastructure such as Redis or a managed gateway/WAF.
- Password change requires the current password, writes a new Argon2 hash and revokes other active sessions.

## Authorization

| Capability | Viewer | Analyst | Administrator |
| --- | --- | --- | --- |
| View dashboard | Yes | Yes | Yes |
| Search footfall records | Yes | Yes | Yes |
| View category/day-of-week analytics | Yes | Yes | Yes |
| Upload and validate dataset | No | Yes | Yes |
| Import dataset | No | Yes | Yes |
| View import issues | No | Yes | Yes |
| Run event comparison | No | Yes | Yes |
| Export filtered CSV | Yes | Yes | Yes |
| Generate saved reports | No | Yes | Yes |
| Manage users | No | No | Yes |
| View audit logs | No | No | Yes |
| Deactivate datasets | No | No | Yes |

The UI may hide unavailable controls, but the API must still reject forbidden requests with HTTP 403.

## Upload Security

Controls:

- Accept `.csv` only.
- Limit file size to 20 MB.
- Strip client-supplied paths from filenames.
- Store files using server-generated names.
- Hash uploaded file content with SHA-256.
- Validate header before row import.
- Never mutate the original uploaded file in place.
- Parse CSV using a structured parser, not ad hoc string splitting.
- Treat every uploaded value as untrusted until validated.

Implemented controls, 2026-07-30:

- CSV upload endpoints require Analyst or Administrator role.
- File extension and CSV-like content type are checked before parsing.
- `CSV_UPLOAD_MAX_BYTES` defaults to `5000000`; oversized uploads return HTTP 413.
- Validation reads at most one byte beyond the limit before rejecting.
- Parsing uses Python's `csv.DictReader`, not manual string splitting.
- Rows with more values than the header are rejected as malformed CSV.
- Original uploaded dataset files are not mutated; source row numbers and raw values are preserved in database records/issues.
- Duplicate imports are blocked by SHA-256 checksum unless explicitly confirmed.

## Data Validation Security

Validation rules come from `docs/data/import-validation-rules.md` and `docs/data/validation-rules.json`.

Important controls:

- `VAL-019` prevents silent aggregate mixing in analytics requests.
- Calendar dates and category labels are stored separately.
- Blank event names are preserved.
- Reconciliation failures are warnings, not automatic silent corrections.
- Outliers are warnings, not deletions.

## Error Handling

API errors use:

- HTTP 400 for invalid input.
- HTTP 401 for unauthenticated protected access.
- HTTP 403 for authenticated users without permission.
- HTTP 404 for inaccessible or missing resources.
- HTTP 409 for state conflicts, such as importing a deactivated dataset.
- HTTP 500 for unexpected failures with a generic user-safe message.

Responses must include `request_id` and a stable error code. Production-mode responses must not include stack traces, SQL statements, filesystem paths or secrets.

## Audit Design

Audit these actions:

- Login success and failure.
- Logout.
- Dataset validation started/completed/failed.
- Dataset import started/completed/failed.
- CSV export generated.
- Report generated.
- User created, updated, disabled or role-changed.
- Dataset deactivated.
- Forbidden access attempts for sensitive actions.

Audit records include actor, action, target, outcome, timestamp and request ID. They are append-only through application routes.

Implemented authentication audit coverage:

- `auth.login.success`
- `auth.login.failure`
- `auth.logout`
- `auth.password_changed`
- `auth.password_change.failure`

Audit details intentionally exclude passwords, full session tokens and password hashes.

## Privacy Design

The footfall dataset is aggregate data and does not contain observed personal identifiers. User accounts are the main personal data handled by the application.

Controls:

- Collect only account data needed for authentication and audit.
- Do not expose password hashes in API responses.
- Limit audit-log access to Administrators.
- Avoid storing unnecessary IP/user-agent data unless justified for local demonstration or security diagnostics.

## Local Demonstration Security

For a clean local demonstration:

- Seed demo users with clearly labelled non-production credentials.
- Use local-only secrets from `.env`.
- Document that demo credentials must not be reused.
- Allow SQLite fallback only for local use.
- Disable debug stack traces in any submitted demo mode.

## Focused Security Review, 2026-07-30

Reviewed implementation against the authentication and access-control requirements:

- Authentication is enforced by FastAPI dependencies, not by front-end visibility.
- Protected endpoints return HTTP 401 when the session cookie is missing, expired, revoked or linked to an inactive account.
- Role checks return HTTP 403 when a Viewer attempts analyst actions or an Analyst attempts administrator actions.
- Administrator-only user and audit-log listing routes are protected server-side.
- Login responses use generic credential errors for invalid passwords, unknown users and inactive users.
- Audit rows are written for successful and failed login attempts and do not include submitted passwords.
- Session tokens are random, opaque and stored only as hashes server-side.
- Logout marks the session revoked and deletes the cookie client-side.
- Remaining production hardening: use HTTPS with `AUTH_COOKIE_SECURE=true`, replace the in-process login limiter with a shared limiter in multi-instance deployments, and add CSRF protection if future unsafe browser form workflows are exposed beyond JSON API calls.
