# HUEY Mobile — Technical Design Document

**Version:** 3.0
**Date:** April 22, 2026
**Owner:** Michael "Mike" — TabbiTech
**Status:** Draft
**Supersedes:** HUEY Tech Design v2 (pre-pivot scope)

---

## 1. Purpose & Scope

This document describes the technical architecture for HUEY Mobile v1 (MVP). It covers the mobile client, backend services, data model, APIs, offline/sync design, authentication, infrastructure, and deployment.

Product scope and rationale live in the [PRD v2](./PRD.md). UX specifications live in the [UI/UX Design v2](./uiux-design.md). This document assumes familiarity with both.

---

## 2. System Overview

HUEY is a client-server mobile application.

```
┌─────────────────────┐         ┌──────────────────────────────────────┐
│                     │         │             Nginx (TLS)              │
│   iOS / Android     │  HTTPS  │                  │                   │
│  React Native app   │────────▶│         FastAPI (huey-api)           │
│   (Expo SDK)        │         │                  │                   │
│                     │         │     ┌────────────┼──────────┐        │
│  • expo-sqlite      │         │     ▼            ▼          ▼        │
│  • expo-location    │         │  Postgres      Redis       MinIO     │
│  • expo-notifs      │         │    16            7          S3-API   │
│  • Expo Router      │         │                  │                   │
│                     │         │                  │                   │
└─────────────────────┘         │        Celery Worker + Beat          │
         │                      │                                      │
         │  APNs / FCM          │           Docker Compose             │
         └──────────────────────┘                                      │
                                └──────────────────────────────────────┘
```

**Data planes:**
- Durable data: PostgreSQL
- Cache and rate-limit counters: Redis
- Object storage (profile photos, future media): MinIO
- Async jobs (push notifications, scheduled cleanup): Celery

**External services:**
- **Expo Push Service** for notifications, fan-out to APNs and FCM
- **Let's Encrypt** for TLS certificates in staging/production (via Nginx)

---

## 3. Technology Stack

### 3.1 Mobile client

| Layer | Choice | Rationale |
|-------|--------|-----------|
| Framework | React Native (Expo SDK 50+) | Cross-platform iOS/Android from one codebase; Expo handles native build complexity; matches existing HUEY stack |
| Navigation | Expo Router | File-based routing, deep-link-ready out of the box |
| State | Zustand | Lightweight; avoids Redux boilerplate for this scope |
| Forms | React Hook Form + Zod | Type-safe validation |
| Local DB | expo-sqlite | Offline queue for time clock events |
| Secure storage | expo-secure-store | Refresh tokens on-device |
| Location | expo-location | Geofence validation |
| Notifications | expo-notifications | Unified APNs/FCM abstraction |
| HTTP | Tanstack Query + fetch | Caching, retries, invalidation |
| Date/time | date-fns + date-fns-tz | Timezone-aware formatting |
| Testing | Jest + React Native Testing Library | Component + hook tests |

### 3.2 Backend

Carries forward from HUEY v1 unchanged. All service versions match the v1 Docker Compose.

| Service | Version | Role |
|---------|---------|------|
| FastAPI | 0.110+ | HTTP API |
| Uvicorn | latest | ASGI server |
| SQLAlchemy | 2.x | ORM (async mode) |
| Alembic | 1.x | Schema migrations |
| Pydantic | v2 | Request/response validation |
| PostgreSQL | 16 | Durable store |
| Redis | 7 | Cache, rate limiting, Celery broker |
| Celery | 5.x | Async job runner |
| MinIO | latest | S3-compatible object storage |
| Nginx | latest | Reverse proxy, TLS termination |

### 3.3 Auth (carries forward)

- RS256 asymmetric JWT signing, key pair persisted per environment
- Access tokens: 15-minute lifetime
- Refresh tokens: 30-day lifetime, SHA-256 hashed at rest, rotated on every refresh
- Revocation via Redis blacklist, scoped by token `jti`
- Password hashing: Argon2id (via `argon2-cffi`)

---

## 4. Data Model

All tables use UUIDv4 primary keys generated client-side or via `gen_random_uuid()`. All timestamps are `timestamptz` (UTC on the wire; display-time zones applied by clients).

### 4.1 `departments`

| Column | Type | Notes |
|--------|------|-------|
| id | uuid PK | |
| name | text | unique, not null |
| code | text | short display code, e.g. "IT-HELP" |
| geofence_enabled | boolean | default false |
| geofence_polygon | jsonb | nullable; GeoJSON Polygon |
| timezone | text | default `'America/New_York'` |
| created_at, updated_at | timestamptz | |

### 4.2 `users` (extended from v1)

| Column | Type | Notes |
|--------|------|-------|
| id | uuid PK | |
| department_id | uuid FK → departments.id | nullable until user is assigned |
| email | citext | unique |
| password_hash | text | Argon2id |
| first_name, last_name | text | |
| role | enum('member', 'supervisor', 'admin') | default 'member' |
| phone | text | nullable |
| profile_photo_url | text | nullable; points to MinIO object |
| is_active | boolean | default true; soft delete via false |
| created_at, updated_at | timestamptz | |

Indexes: `(department_id)`, `(email)`.

### 4.3 `time_entries`

| Column | Type | Notes |
|--------|------|-------|
| id | uuid PK | |
| user_id | uuid FK → users.id | |
| department_id | uuid FK | denormalized for query perf |
| clock_in_at | timestamptz | not null |
| clock_out_at | timestamptz | nullable while active |
| status | enum('pending', 'approved', 'edited', 'rejected') | default 'pending' after clock-out; no status while clocked in |
| geofence_check_in | enum('ok', 'skipped', 'violation') | |
| geofence_check_out | enum('ok', 'skipped', 'violation') | |
| lat_in, lng_in | float | nullable; submitted by client |
| lat_out, lng_out | float | nullable |
| client_event_id_in | uuid | unique; dedup for offline sync |
| client_event_id_out | uuid | nullable; unique |
| reviewed_by | uuid FK → users.id | nullable |
| reviewed_at | timestamptz | nullable |
| review_note | text | nullable |
| created_at, updated_at | timestamptz | |

Indexes: `(user_id, clock_in_at DESC)`, `(department_id, status, clock_out_at DESC)` for supervisor approval queries, unique index on `client_event_id_in` and `client_event_id_out`.

Constraint: a user can have at most one active (`clock_out_at IS NULL`) time entry. Enforced via a partial unique index: `CREATE UNIQUE INDEX one_active_entry_per_user ON time_entries(user_id) WHERE clock_out_at IS NULL`.

### 4.4 `open_shifts`

| Column | Type | Notes |
|--------|------|-------|
| id | uuid PK | |
| department_id | uuid FK | |
| created_by | uuid FK → users.id | supervisor/admin |
| start_at, end_at | timestamptz | |
| role | text | |
| notes | text | nullable |
| status | enum('open', 'claimed', 'canceled', 'expired') | default 'open' |
| claimed_by | uuid FK → users.id | nullable |
| claimed_at | timestamptz | nullable |
| created_at, updated_at | timestamptz | |

Indexes: `(department_id, status, start_at)` for the "available open shifts" query.

A scheduled Celery Beat job runs every 15 minutes and transitions `status = 'open' AND end_at < now()` to `expired`.

### 4.5 `announcements`

| Column | Type | Notes |
|--------|------|-------|
| id | uuid PK | |
| department_id | uuid FK | |
| created_by | uuid FK → users.id | |
| title | text | |
| body | text | |
| priority | enum('normal', 'high') | default 'normal' |
| is_pinned | boolean | default false |
| created_at, updated_at | timestamptz | |

### 4.6 `announcement_reads`

| Column | Type | Notes |
|--------|------|-------|
| announcement_id | uuid FK → announcements.id | |
| user_id | uuid FK → users.id | |
| read_at | timestamptz | |

Primary key: `(announcement_id, user_id)`.

### 4.7 `push_tokens`

| Column | Type | Notes |
|--------|------|-------|
| id | uuid PK | |
| user_id | uuid FK → users.id | |
| expo_push_token | text | unique |
| platform | enum('ios', 'android') | |
| created_at, updated_at | timestamptz | |
| last_seen_at | timestamptz | updated on each app foreground |

### 4.8 `audit_log`

| Column | Type | Notes |
|--------|------|-------|
| id | uuid PK | |
| actor_id | uuid FK → users.id | |
| action | text | e.g. "time_entry.approve", "user.role_change" |
| target_type | text | e.g. "time_entry", "user" |
| target_id | uuid | |
| metadata | jsonb | action-specific details |
| created_at | timestamptz | |

Append-only. No updates. Indexed on `(actor_id, created_at DESC)` and `(target_type, target_id)`.

### 4.9 `refresh_tokens`

Carries forward from v1 auth module. Hashed token value, user reference, expiry, revocation flag, rotation chain reference.

---

## 5. API Design

REST over HTTPS. All endpoints versioned under `/api/v1/`. JSON request and response bodies. Bearer token auth on all non-auth endpoints.

### 5.1 Error format

All errors return JSON with consistent shape:

```json
{
  "error": {
    "code": "TIME_ENTRY_ALREADY_ACTIVE",
    "message": "You are already clocked in.",
    "details": {}
  },
  "request_id": "req_01HX..."
}
```

Error codes are stable strings, documented per endpoint.

### 5.2 Endpoint groups

**Auth**
- `POST /api/v1/auth/register` — create account
- `POST /api/v1/auth/login` — exchange credentials for access + refresh tokens
- `POST /api/v1/auth/refresh` — rotate refresh token, return new pair
- `POST /api/v1/auth/logout` — revoke refresh token

**Users & Directory**
- `GET /api/v1/users/me` — current user profile
- `PATCH /api/v1/users/me` — update own editable fields (phone, profile_photo_url)
- `GET /api/v1/departments/me/users` — directory listing (same department only)
- `GET /api/v1/users/{id}` — profile card (same department only)
- `PATCH /api/v1/users/{id}` — admin only: role, email, department

**Departments**
- `GET /api/v1/departments/me` — own department details
- `PATCH /api/v1/departments/{id}` — admin only: name, geofence settings

**Time Clock**
- `POST /api/v1/time-entries/clock-in` — body: `{client_event_id, occurred_at, lat, lng}`
- `POST /api/v1/time-entries/clock-out` — body: `{client_event_id, occurred_at, lat, lng}`
- `GET /api/v1/time-entries` — query params: `from`, `to`, `user_id` (supervisor only), `status`
- `GET /api/v1/time-entries/me/summary` — weekly + pay-period totals
- `POST /api/v1/time-entries/sync` — batch endpoint for offline replay (see §7.3)

**Time Approval (supervisor/admin)**
- `GET /api/v1/time-entries/pending` — department pending queue
- `POST /api/v1/time-entries/{id}/approve`
- `POST /api/v1/time-entries/{id}/edit` — body: `{clock_in_at?, clock_out_at?, review_note}`
- `POST /api/v1/time-entries/{id}/reject` — body: `{review_note}`

**Open Shifts**
- `GET /api/v1/open-shifts` — query params: `status` (default `open`), `from`, `to`
- `POST /api/v1/open-shifts` — supervisor/admin
- `POST /api/v1/open-shifts/{id}/claim` — member action; atomic
- `POST /api/v1/open-shifts/{id}/cancel` — supervisor/admin, only while unclaimed

**Announcements**
- `GET /api/v1/announcements` — department-scoped list, newest first, pinned on top
- `POST /api/v1/announcements` — supervisor/admin
- `PATCH /api/v1/announcements/{id}` — author or admin
- `DELETE /api/v1/announcements/{id}` — author or admin
- `POST /api/v1/announcements/{id}/read` — idempotent; marks announcement_reads row

**Push Tokens**
- `POST /api/v1/push/register` — register device token
- `DELETE /api/v1/push/tokens/{id}` — remove token (logout or device change)

**Health & Meta**
- `GET /healthz` — liveness
- `GET /readyz` — readiness (DB + Redis reachable)
- `GET /api/v1/me/ping` — authenticated heartbeat; updates push_tokens.last_seen_at

### 5.3 Pagination

List endpoints support cursor pagination via `cursor` and `limit` query params. Default limit 50, max 200. Response includes `next_cursor` when more results exist.

### 5.4 Rate limiting

Redis-backed token bucket per user + per IP:
- Auth endpoints: 5 login attempts per 15 minutes per IP
- Clock endpoints: 60 requests per minute per user (generous; protects against misbehaving clients)
- All other authenticated endpoints: 120 requests per minute per user

---

## 6. Authentication & Authorization

### 6.1 Authentication flow

Carries forward from HUEY v1, unchanged in mechanics.

1. Client calls `POST /auth/login` with email + password.
2. Server verifies password hash (Argon2id), issues:
   - Access token (JWT, RS256, 15-minute expiry, `typ: "access"`)
   - Refresh token (opaque-looking random string, 30-day expiry, stored SHA-256 hashed in `refresh_tokens`)
3. Client stores refresh token in `expo-secure-store`, access token in memory.
4. Every API call includes `Authorization: Bearer <access_token>`.
5. On 401 with `TOKEN_EXPIRED`, client calls `POST /auth/refresh` with the refresh token.
6. Server validates, rotates (issues new pair, marks old refresh token revoked), returns new pair.
7. On logout, client calls `POST /auth/logout`; server revokes the refresh token and adds access token `jti` to Redis blacklist for its remaining lifetime.

### 6.2 Authorization model

Three roles — `member`, `supervisor`, `admin` — scoped per department. All resources are filtered to the user's department at the query layer via a FastAPI dependency: `get_current_user_and_department`.

A centralized `require_role(*roles)` dependency decorates endpoints that require elevation.

**Permission matrix.**

| Action | Member | Supervisor | Admin |
|--------|:---:|:---:|:---:|
| Clock in / out | ✓ | ✓ | ✓ |
| View own time entries | ✓ | ✓ | ✓ |
| View department time entries | — | ✓ | ✓ |
| Approve / edit / reject time entries | — | ✓ | ✓ |
| Post open shift | — | ✓ | ✓ |
| Claim open shift | ✓ | ✓ | ✓ |
| Cancel own open shift | — | ✓ | ✓ |
| Cancel any open shift | — | — | ✓ |
| Post announcement | — | ✓ | ✓ |
| Edit / delete own announcement | — | ✓ | ✓ |
| Edit / delete any announcement | — | — | ✓ |
| View directory | ✓ | ✓ | ✓ |
| Edit own profile | ✓ | ✓ | ✓ |
| Edit another user's role | — | — | ✓ |
| Edit department settings | — | — | ✓ |

---

## 7. Offline & Sync Architecture

Only the time clock is offline-capable in v1. Everything else is online-only with graceful error states. This is a deliberate scope choice (see [PRD §7.1](./PRD.md)).

### 7.1 Why time clock specifically

A student worker in a basement lab at clock-in time cannot reach the network. The cost of failure is direct: hours lost, pay disputed, supervisor reconciling by hand. Offline support converts that from a workflow break into a non-event.

By contrast, browsing the directory offline, claiming an open shift offline, or reading an announcement offline — none of these have the same criticality. The directory is read-only cache-friendly; open shifts need server-side race resolution (offline claiming is meaningless); announcements are cached by the standard HTTP layer.

### 7.2 Client-side design

The RN app maintains a local SQLite database via `expo-sqlite`. One table is relevant to sync:

```sql
CREATE TABLE queued_time_events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  client_event_id TEXT NOT NULL UNIQUE,   -- UUID v4
  event_type TEXT NOT NULL,               -- 'clock_in' or 'clock_out'
  occurred_at TEXT NOT NULL,              -- ISO 8601 UTC
  lat REAL, lng REAL,
  sync_status TEXT NOT NULL DEFAULT 'pending', -- 'pending' | 'synced' | 'failed'
  sync_attempts INTEGER NOT NULL DEFAULT 0,
  last_attempt_at TEXT,
  last_error TEXT,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
```

**On clock-in / clock-out tap:**

```
1. generate client_event_id (UUIDv4)
2. insert row into queued_time_events with status='pending'
3. update in-memory clock state immediately (optimistic UI)
4. fire background sync:
   - attempt POST /time-entries/clock-{in|out}
   - on 2xx: mark synced
   - on network error: leave pending; retry later
   - on server error (4xx): mark failed; surface to user
```

**Sync triggers:**
- App foreground
- Network reconnect (via `@react-native-community/netinfo`)
- Manual pull-to-refresh on the dashboard
- 30-second poll while any event is pending

**Ordering:** events sync in `created_at` order. Clock-in always precedes its matching clock-out, so ordering preserves pairing.

### 7.3 Server-side design

**Idempotency.** The `client_event_id_in` and `client_event_id_out` columns on `time_entries` have unique constraints. On `POST /clock-in`:

```sql
INSERT INTO time_entries (id, user_id, department_id, clock_in_at, client_event_id_in, ...)
VALUES (...)
ON CONFLICT (client_event_id_in) DO NOTHING
RETURNING id;
```

If the insert conflicts (client retried a successful event), the existing row is returned via a follow-up SELECT. The API response is the same either way — the client doesn't know or care whether it was a first try or a retry.

**Matching clock-out to clock-in.** `POST /clock-out` finds the user's active entry (the one with `clock_out_at IS NULL`), sets `clock_out_at` and `client_event_id_out`. The unique constraint on `client_event_id_out` prevents double-close.

**Batch sync endpoint.** `POST /time-entries/sync` accepts an array of events in chronological order and processes them in a single transaction. Returns per-event status. Used when the client has a large backlog (rare, but possible after a long offline period).

### 7.4 Edge cases handled

- **User clocks in offline, phone dies, phone comes back online days later.** Event still syncs. The `occurred_at` is the client's original timestamp, not the sync time.
- **User clocks in offline, supervisor manually creates an entry via edit, user syncs.** The supervisor's entry is separate; the synced offline entry shows up as a new entry (possibly duplicate-looking). Supervisor resolves via edit/reject. This is a rare case and the acceptable cost of the simpler design.
- **Client clock is wrong.** The server logs `client_reported_at` and `server_received_at` both. Display uses `client_reported_at`; audit uses both.
- **Clocks go back (DST).** All timestamps UTC on the wire; DST handled at display time only.

---

## 8. Push Notifications

### 8.1 Delivery pipeline

```
Trigger (new announcement, approval, etc.)
  │
  ▼
Celery task: enqueue_push
  │
  ▼
Query: SELECT expo_push_token FROM push_tokens WHERE user_id IN (...)
  │
  ▼
POST https://exp.host/--/api/v2/push/send  (batched, up to 100 per request)
  │
  ▼
Expo fan-out → APNs (iOS) or FCM (Android)
```

Expo's push service is used as an abstraction over APNs and FCM. This avoids managing native push certificates directly and matches the Expo-native toolchain.

### 8.2 Triggers in v1

| Event | Recipients | Priority |
|-------|-----------|----------|
| New announcement (normal) | All department members | normal |
| New announcement (high) | All department members | high (content-available + alert) |
| Time entry approved | Entry author | normal |
| Time entry rejected | Entry author | high |
| Time entry edited by supervisor | Entry author | normal |
| New open shift posted | All department members | normal |

### 8.3 Dedup and preferences

- Redis key `push_dedup:{user_id}:{event_type}` with 60-second TTL prevents rapid-fire duplicate notifications.
- v1 has no per-feature preferences. A single "notifications on/off" toggle exists in Settings. v1.2 introduces per-feature preferences.

### 8.4 Delivery reliability

- Expo receipt API is polled 5 minutes after send to detect failures.
- On `DeviceNotRegistered` error, the push token is removed from `push_tokens`.
- No delivery guarantees stronger than best-effort. Critical flows do not depend on push; they show in-app state as well.

---

## 9. File Storage

MinIO hosts object storage in dev and staging. Production would move to AWS S3 or a managed equivalent (not in v1 scope).

**Upload flow (profile photos):**

1. Client: `POST /api/v1/users/me/photo/presign` → server returns `{upload_url, object_key, fields}`.
2. Client uploads the file directly to MinIO using the presigned URL. Server is not in the upload path.
3. Client: `POST /api/v1/users/me/photo/confirm` with `{object_key}`. Server validates the object exists, updates `users.profile_photo_url`.

**Object key format:** `profile-photos/{user_id}/{uuid}.{ext}`

**Access:** photos are served via signed URLs with 1-hour TTL. The signing is done server-side on each read request (`GET /users/{id}` returns a fresh URL in the response).

**Size / type limits:**
- Max 5 MB per photo
- MIME types: `image/jpeg`, `image/png`, `image/webp` only
- Enforced server-side in the presign handler

---

## 10. Infrastructure

### 10.1 Docker Compose layout

The v1 backend inherits HUEY v1's `docker/huey-api/` directory. Services:

| Service | Image | Purpose |
|---------|-------|---------|
| huey-api | built from `./api` | FastAPI app |
| huey-db | postgres:16 | Primary database |
| huey-redis | redis:7 | Cache + Celery broker |
| huey-minio | minio/minio | Object storage |
| huey-celery-worker | built from `./api` | Async jobs |
| huey-celery-beat | built from `./api` | Scheduled jobs |
| huey-nginx | nginx:alpine | Reverse proxy, TLS |

All services on a shared Docker bridge network (`huey_net`). Data volumes for Postgres, Redis, and MinIO are named volumes with backups documented separately.

**Known fix to carry over from HUEY v1:** celery-beat requires `--schedule=/tmp/celerybeat-schedule` in its command to avoid permission issues with the default schedule file location. Apply in the compose command override.

### 10.2 Environment configuration

Three environment files, loaded by each service via `env_file`:
- `.env.local` — local dev (Postgres on localhost, MinIO with default creds, TLS off)
- `.env.staging` — staging VPS (real secrets, Let's Encrypt cert, mild rate limits)
- `.env.production` — production (not active in v1 scope; documented)

Secrets never committed. `.env.example` lists all expected keys with dummy values.

### 10.3 Scheduled jobs (Celery Beat)

| Job | Frequency | Purpose |
|-----|-----------|---------|
| expire_open_shifts | every 15 min | Transition open shifts past `end_at` to `expired` |
| cleanup_push_tokens | daily | Remove tokens not seen in 30 days |
| cleanup_revoked_tokens | daily | Remove refresh tokens past expiry |
| snapshot_audit_log | weekly | Archive audit log rows older than 90 days |

---

## 11. Security

### 11.1 Carries forward from HUEY v1 Security Architecture v2

- TLS 1.2+ required in staging and production; HTTP rejected.
- HSTS header set.
- Passwords hashed with Argon2id, memory cost 64 MB, iterations 3.
- JWT signing keypair (RS256) rotated via `kid` header; multiple active `kid`s supported during rotation windows.
- Refresh tokens hashed at rest (SHA-256), rotated on every refresh, single-use (rotation chain tracked).
- Meta-test scans all routes for auth coverage; CI fails if an endpoint is unprotected.
- CORS: allow-list of origins (the deployed web domain in future; none in v1 since there's no web client).

### 11.2 Additions for v2

- **Audit log** on sensitive actions (see §4.8 schema). Written via a FastAPI middleware decorator `@audit("time_entry.approve")`. Append-only; never updated.
- **Department scoping middleware.** Every resource handler receives `current_department` as a dependency; queries are automatically filtered. A linter rule (custom FastAPI dep check) verifies that no resource handler returns data outside `current_department` without explicit `admin_override` marker.
- **Geofence validation.** Server-side check on every clock-in/out when department has geofencing enabled. Uses `shapely` to check point-in-polygon. Client-reported coordinates are trusted for v1 (no server-side anti-spoofing); v2 may add plausibility checks.

### 11.3 FERPA alignment (portfolio, not certified)

HUEY does not store grades or academic records. The data it holds — hours worked, department membership, phone/email — overlaps partly with employment records. The system is designed with FERPA principles in mind:

- **Department isolation.** A user in Department A cannot read or affect data in Department B. Enforced at the query layer.
- **Minimal data.** No SSN, no DOB, no home address, no grade info.
- **Audit trail** on administrative actions.
- **Right to access** is implicit (users see all their own data).
- **Retention.** Time entries retained for 7 years (payroll compliance); profile data for duration of employment plus 1 year; audit log archived weekly, retained 7 years.

**Not certified.** This is a portfolio project without a DSU-signed data agreement. If DSU ever adopts, a formal review is required before any production data touches the system.

---

## 12. Observability

### 12.1 Logging

- Structured JSON logs via `structlog`.
- Every request gets a `request_id` (ULID); propagated into logs and response headers.
- Log levels: DEBUG (local), INFO (staging), WARNING (production).
- No PII in logs beyond user IDs.

### 12.2 Metrics

- FastAPI middleware exports Prometheus-compatible metrics: request count, latency histogram, error rate per endpoint.
- Celery metrics: task success/failure count, duration per task type.
- Database: pg_stat_statements enabled in staging for query profiling.

### 12.3 Tracing

Not in v1. OpenTelemetry hooks noted as a v1.2 addition.

### 12.4 Alerting

Not in v1 (no production deployment). Staging alerts limited to Uptime Robot checking `/readyz`.

---

## 13. Deployment

### 13.1 Mobile

- **iOS (v1):** TestFlight distribution via EAS Build and EAS Submit. Build bumped per release in `app.config.ts`.
- **Android (v1.1):** Google Play Internal Track via EAS Submit.
- App signing: EAS-managed credentials.
- Over-the-air updates: `expo-updates` for non-native changes. Native changes require a new build.

### 13.2 Backend (staging)

- Single VPS (DigitalOcean droplet or Hetzner VPS, 4 GB RAM / 2 vCPU starting).
- Ubuntu 24.04 LTS.
- Docker + Docker Compose installed.
- Let's Encrypt cert via `certbot` with Nginx plugin; auto-renewed.
- Deployed via `git pull && docker compose up -d --build`.
- Backups: nightly `pg_dump` to a separate object store (S3 or Backblaze); 30-day retention.

### 13.3 Backend (production, deferred)

If DSU IT adopts, production would move to a managed Kubernetes cluster or a pair of VPS hosts with a managed Postgres. This is out of v1 scope.

---

## 14. Migration from HUEY v1

HUEY v1's database is mostly empty (only the auth module's `users` and `refresh_tokens` tables have data, and that's test accounts). Migration for v2 is practically a fresh start with schema additions.

**Alembic revision plan:**

1. `add_role_to_users` — add `role` enum, default `'member'`.
2. `add_department_to_users` — add `department_id` FK.
3. `create_departments` — new table.
4. `create_time_entries` — new table with partial unique index.
5. `create_open_shifts` — new table with scheduled expiry hook.
6. `create_announcements` + `announcement_reads` — new tables.
7. `create_push_tokens` — new table.
8. `create_audit_log` — new table, append-only.
9. `drop_community_service_tables` — if any exist, archive first via `pg_dump --table=...` then drop.

All migrations tested in `alembic upgrade head && alembic downgrade -1 && alembic upgrade head` loop before merging.

---

## 15. Testing Strategy

### 15.1 Unit tests

- Backend: pytest, `pytest-asyncio` for async handlers. Cover all service functions and auth logic.
- Mobile: Jest for pure logic (date math, local queue state machine).

### 15.2 Integration tests

- Backend: pytest with a test Postgres container (via `testcontainers`). Tests cover full request/response cycles per endpoint, including auth and authorization edge cases.
- Offline sync: simulate network failure / recovery, verify idempotency.

### 15.3 E2E tests

- Detox or Maestro for the mobile app. Smoke tests only in v1 (login, clock in, clock out, claim shift, read announcement).

### 15.4 Load tests

- Locust against the staging backend. Target: 200 concurrent users, representative traffic mix. Not gated but run before v1 launch.

### 15.5 Security tests

- `bandit` and `ruff` in CI for Python.
- `npm audit` and `eslint-plugin-security` for mobile.
- Meta-test (carries forward from v1) verifies every route is auth-protected or explicitly allow-listed.

---

## 16. Open Technical Questions

- **Background sync on iOS.** `expo-task-manager` supports background fetch, but iOS throttles aggressively. Is a foreground-triggered sync enough for v1, or do we invest in proper background sync?
- **Payroll export format.** CSV is planned. Column schema should match DSU's payroll system format if possible. Needs confirmation (out of portfolio scope but worth flagging).
- **Timezone.** All departments assumed to be America/New_York in v1. A `timezone` column exists on `departments` for future flexibility but isn't consumed.
- **Concurrent session on multiple devices.** A user could clock in on phone A and try to clock out on phone B. The partial unique index handles it cleanly (only one active entry per user), but the UX of phone A showing "clocked in" while the server says otherwise needs a server-push reconciliation. Noted as a v1.1 concern.
- **Soft delete vs hard delete for users.** `is_active = false` is the current plan. Confirm HR retention requirements if DSU adoption happens.

---

## 17. Related Documents

- [Product Requirements v2](./PRD.md)
- [UI/UX Design v2](./uiux-design.md)
- HUEY v1 Security Architecture v2 (existing, referenced not duplicated)
- HUEY v1 auth module source at `huey/docker/huey-api` (carries forward)

---

## 18. Version History

| Version | Date | Notes |
|---------|------|-------|
| 2.0 | Spring 2026 | HUEY v1 tech design (workforce + community service) |
| 3.0 | April 22, 2026 | Pivot to Connecteam-style team platform; offline-first time clock; audit log; removed community service models |

---

*This document is part of the HUEY Mobile TabbiTech project. Not an official Delaware State University system.*
